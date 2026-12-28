"""Keeping the local store and the user's calendar in step (S008, ADR-0004).

Each run first receives what changed on the calendar (S008b: ``sync-collection`` with the
stored token), uploads the documents the server does not have (S009a), brings the rail
cards and the inbox in step (S055b, S025c), then sends the
store's outbox (S008a), as events in KDE Itinerary's format (S007). Documents go before
events, so that an event never names a document the server lacks. Nothing happens
without an account and a chosen calendar; an unreachable server leaves everything for
the next run.

When the same event changed both here and on the server (S008c), the server's version
wins: the local change is dropped and the run names the reservation, so that the UI
can say so. No merge, no choice, in v1 (ADR-0004).
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

import icalendar

from escale_core.account import Account
from escale_core.documents import upload
from escale_core.extraction import ExtractedReservation
from escale_core.i18n import ngettext
from escale_core.ical_mapping import entries_in, new_entry, to_ics, user_alarms
from escale_core.inbox import Inbox
from escale_core.nextcloud import (
    ChangeRefused,
    EventChanged,
    NextcloudError,
    NextcloudServer,
    Problem,
    RemoteEvent,
    event_href,
)
from escale_core.pass_sync import PassSync
from escale_core.passes import PassBook
from escale_core.store import ReservationStore
from escale_core.transfers import LeaveHome


@dataclass(frozen=True)
class SyncReport:
    sent: int = 0
    received: int = 0
    """Events added, changed or removed locally because the calendar changed."""
    changed_elsewhere: tuple[ExtractedReservation, ...] = ()
    """Reservations whose local change gave way to the server's version (S008c)."""
    problem: Problem | None = None
    """Why the run stopped early (server unreachable, credentials refused)."""
    uploaded: int = 0
    """Documents put on the server (S009a)."""
    detail: str | None = None
    """What failed, to show with ``problem`` (S066): the request, the item, the status."""
    cards: int = 0
    """Rail cards sent, received or removed (S055b)."""
    inbox: int = 0
    """Inbox files sent, listed or gone (S025c)."""


@dataclass
class _Run:
    received: int = 0
    sent: int = 0
    uploaded: int = 0
    cards: int = 0
    inbox: int = 0
    changed_elsewhere: list[ExtractedReservation] = field(default_factory=list)
    settled: set[str] = field(default_factory=set)
    """Hrefs whose conflict this run already resolved: not sent again."""
    refused: list[str] = field(default_factory=list)
    """Writes the server refused; the others went, these wait for the next run."""

    def report(self, problem: Problem | None = None, detail: str | None = None) -> SyncReport:
        if problem is None and self.refused:
            problem = Problem.REFUSED_CHANGE
            first = self.refused[0]
            n = len(self.refused)
            detail = (
                first
                if n == 1
                else ngettext(
                    "{n} change, the first: {first}", "{n} changes, the first: {first}", n
                ).format(n=n, first=first)
            )
        return SyncReport(
            self.sent,
            self.received,
            tuple(self.changed_elsewhere),
            problem,
            self.uploaded,
            detail,
            self.cards,
            self.inbox,
        )


class Sync:
    def __init__(
        self,
        store: ReservationStore,
        account: Account,
        reminders: Callable[[], bool] = lambda: True,
        passes: PassBook | None = None,
        inbox: Inbox | None = None,
        leaving: Callable[[ExtractedReservation], LeaveHome | None] | None = None,
    ) -> None:
        """``reminders``: whether the events written carry Escale's reminders (S065);
        ``passes``: the rail cards to keep in step with the server's (S055b);
        ``inbox``: the files waiting for a Linux Escale (S025c); ``leaving``: when to
        leave home for a first train, Escale's alarm then (S098)."""
        self._store, self._account, self._reminders = store, account, reminders
        self._passes, self._inbox, self._leaving = passes, inbox, leaving
        self._running = asyncio.Lock()

    async def run(self) -> SyncReport:
        """Receive, then send; one run at a time."""
        async with self._running:
            target = self._account.target()
            if target is None:
                return SyncReport()
            server, calendar = target
            run = _Run()
            try:
                # events of a calendar chosen before go to this one; else the full
                # listing below would take them for events deleted elsewhere
                await self._store.relocate(calendar)
                await self._pull(server, calendar, run)
                await self._upload(server, run)
                if self._passes is not None:  # S055b
                    run.cards = await PassSync(self._passes).run(server)
                if self._inbox is not None:  # S025c
                    run.inbox = await self._inbox.sync(server)
                await self._delete(server, run)
                await self._push(server, calendar, run)
            except NextcloudError as e:
                return run.report(e.problem, e.detail or None)
            return run.report()

    async def _apply(self, event: RemoteEvent, run: _Run, force: bool = False) -> None:
        """The calendar's version of ``event``. A local change waiting to be sent is
        dropped for it (S008c), and the reservation named in the report."""
        for entry in entries_in(event.ics):
            kept = await self._store.received(
                entry.uid,
                event.href,
                event.etag,
                entry.reservations,
                force,
                entry.trip,
                entry.trip_id,
            )
            if not kept:
                await self._store.received(
                    entry.uid,
                    event.href,
                    event.etag,
                    entry.reservations,
                    True,
                    entry.trip,
                    entry.trip_id,
                )
            run.received += 1
            if force or not kept:
                run.changed_elsewhere.append(entry.reservations[0])
                run.settled.add(event.href)

    async def _gone(self, href: str, run: _Run, local: Sequence[ExtractedReservation]) -> None:
        """The event at ``href`` was deleted elsewhere; a local change of it gives way."""
        if not await self._store.removed(href):
            await self._store.removed(href, force=True)
            run.settled.add(href)
            if local:
                run.changed_elsewhere.append(local[0])
        run.received += 1

    async def _pull(self, server: NextcloudServer, calendar: str, run: _Run) -> None:
        pending = {o.href: o.batch for o in await self._store.unsent() if o.href}
        token = await self._store.calendar_token(calendar)
        changes = await server.changes(calendar, token)
        known = {h: e for h, e in (await self._store.events()).items() if h.startswith(calendar)}
        doomed = await self._store.doomed_events()
        for event in changes.changed:
            if event.href in doomed:  # deleted here (S036d)
                if doomed[event.href] == event.etag:
                    continue  # unchanged since: deleted below
                await self._store.event_deleted(event.href)  # changed elsewhere: it wins
                await self._apply(event, run, force=True)
            elif known.get(event.href) != event.etag:  # else: what this device sent
                await self._apply(event, run)
        for href in changes.removed:
            if href in doomed:  # deleted elsewhere too
                await self._store.event_deleted(href)
        gone = list(changes.removed)
        if changes.full:
            listed = {e.href for e in changes.changed}
            gone += [href for href in known if href not in listed]
        for href in gone:
            if href in known:
                await self._gone(href, run, pending.get(href, ()))
        await self._store.set_calendar_token(calendar, changes.token)

    async def _upload(self, server: NextcloudServer, run: _Run) -> None:
        for document, path in await self._store.unsent_documents():
            content = await asyncio.to_thread(path.read_bytes)
            try:
                if await upload(server, document, content):
                    run.uploaded += 1
            except ChangeRefused as e:  # this one waits; the others still go
                run.refused.append(e.detail)
                continue
            await self._store.document_sent(document.id)

    async def _delete(self, server: NextcloudServer, run: _Run) -> None:
        """Delete the events of deleted trips (S036d); one changed elsewhere since comes
        back, as the server wins a conflict (S008c)."""
        for href, etag in (await self._store.doomed_events()).items():
            try:
                await server.delete_event(href, etag)
            except ChangeRefused as e:  # this one waits; the others still go
                run.refused.append(e.detail)
                continue
            except EventChanged:
                await self._store.event_deleted(href)
                current = await server.get_event(href)
                if current is not None:
                    await self._apply(current, run, force=True)
                continue
            await self._store.event_deleted(href)
            run.sent += 1

    async def _push(self, server: NextcloudServer, calendar: str, run: _Run) -> None:
        for outgoing in await self._store.unsent():
            if outgoing.href in run.settled:
                continue
            batch = outgoing.batch or (outgoing.reservation,)
            kept: list[icalendar.Component] = []
            if outgoing.href is not None:  # the user's own alarms stay (S065)
                current = await server.get_event(outgoing.href)
                kept = user_alarms(current.ics) if current is not None else []
            try:
                entry = new_entry(
                    list(batch), uid=outgoing.uid, trip=outgoing.trip, trip_id=outgoing.trip_id
                )
                ics = to_ics([entry], self._reminders(), kept, self._leaving)
            except ValueError:
                continue  # no date: no calendar event
            href = outgoing.href or event_href(calendar, entry.uid)
            try:
                etag = await server.put_event(href, ics, outgoing.etag)
            except ChangeRefused as e:  # this one waits; the others still go
                run.refused.append(e.detail)
                continue
            except EventChanged:
                # changed on the server after the pull: its version wins (S008c)
                current = await server.get_event(href)
                if current is None:
                    await self._gone(href, run, batch)
                else:
                    await self._apply(current, run, force=True)
                continue
            await self._store.sent(batch, entry.uid, href, etag)
            run.sent += 1
