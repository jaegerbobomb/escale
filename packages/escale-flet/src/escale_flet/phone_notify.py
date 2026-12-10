"""Android notifications while Escale runs (S041c): Escale's ``escale-notify`` extension,
a Flet service whose Dart side wraps ``flutter_local_notifications`` (BSD-3-Clause).

``PhoneNotifier`` is the core's ``Notifier`` on a phone, as ``FreedesktopNotifier`` is
on Linux. Only a built APK has the Dart side (``src/flutter/flet_escale_notify``); on
Android 13 and later it asks for the notification permission the first time one is
shown. Refused, or failing, a notice is lost: the change stays shown in the app.

No ``from __future__ import annotations`` here, as in ``share.py``: Flet reads a
service's annotations at run time.
"""

import logging
import zlib
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol

import flet as ft
from flet.controls.base_control import control
from flet.controls.services.service import Service

from escale_core.notifications import Notice
from escale_core.reminders import Reminder
from escale_core.ticket_notices import TicketNotice

log = logging.getLogger(__name__)

ANSWER_WITHIN = 120.0
"""Seconds: the first notification waits for the user to answer Android's question."""


FIRST_TICKET = 2_000_000
"""A ticket's notice has an id of its own, from its booking (the Dart side's
``_firstTicket``): planned again while shown, it is replaced, not doubled (S083)."""


def ticket_id(key: str) -> int:
    return FIRST_TICKET + zlib.crc32(key.encode()) % 1_000_000


@dataclass
class OpenedEvent(ft.Event["EscaleNotify"]):
    """A reminder or a ticket's notice was tapped (S083): the booking it opens."""

    key: str = ""


@control("EscaleNotify")
class EscaleNotify(Service):
    """The phone's notifications; ``on_opened`` gets each tap, the one that launched
    Escale included (S083)."""

    on_opened: ft.EventHandler[OpenedEvent] | None = None

    async def notify(self, id: int, title: str, body: str, group: str) -> bool:
        """Show one notification; whether it was shown."""
        shown = await self._invoke_method(
            "notify",
            {"id": id, "title": title, "body": body, "group": group},
            timeout=ANSWER_WITHIN,
        )
        return shown is True

    async def plan(
        self, reminders: list[dict[str, Any]], tickets: list[dict[str, Any]] | None = None
    ) -> bool:
        """Replace the planned reminders (S041d) and tickets' notices (S083); whether
        they were planned."""
        planned = await self._invoke_method(
            "plan", {"reminders": reminders, "tickets": tickets or []}, timeout=ANSWER_WITHIN
        )
        return planned is True


class Shows(Protocol):
    async def notify(self, id: int, title: str, body: str, group: str) -> bool: ...


class Plans(Protocol):
    async def plan(
        self, reminders: list[dict[str, Any]], tickets: list[dict[str, Any]] | None = None
    ) -> bool: ...


@dataclass
class PhoneNotifier:
    """``service``: ``EscaleNotify``, or a stand-in in the tests."""

    service: Shows
    shown: int = 0
    refused: int = 0

    async def notify(self, notice: Notice) -> None:
        number = self.shown + self.refused + 1  # each notice its own notification
        try:
            done = await self.service.notify(
                number, notice.title, "\n".join(notice.lines), notice.key
            )
        except Exception as error:  # no Dart side, a timeout, the plugin failing
            log.warning("No notification: %s: %s", type(error).__name__, error)
            done = False
        if done:
            self.shown += 1
        else:
            self.refused += 1


@dataclass
class PhoneReminders:
    """The core's ``ReminderPlanner`` on a phone (S041d): the reminders go to Android,
    which shows them at their time, Escale running or not. The same list is not sent
    twice, and an empty one only to clear reminders planned before (so that a phone
    with nothing to remind is not asked for the permission)."""

    service: Plans
    planned: tuple[tuple[Reminder, ...], tuple[TicketNotice, ...]] | None = None

    async def plan(
        self, reminders: Sequence[Reminder], tickets: Sequence[TicketNotice] = ()
    ) -> None:
        wanted = (tuple(reminders), tuple(tickets))
        if wanted == self.planned or (wanted == ((), ()) and not self.planned):
            return
        items = [
            {"at": _ms(m.at), "title": m.title, "body": m.body, "key": m.key} for m in wanted[0]
        ]
        notices = [
            {
                "id": ticket_id(n.key),
                "start": _ms(n.start),
                "end": _ms(n.end),
                "title": n.title,
                "body": n.body,
                "key": n.key,
            }
            for n in wanted[1]
        ]
        try:
            done = await self.service.plan(items, notices)
        except Exception as error:  # no Dart side, a timeout, the plugin failing
            log.warning("No reminders planned: %s: %s", type(error).__name__, error)
            done = False
        self.planned = wanted if done else None


def _ms(moment: datetime) -> int:
    return int(moment.timestamp() * 1000)


def phone_notifier(on_opened: Callable[[str], Any] | None = None) -> Any:
    """The phone's notifier; its service joins the current page. ``on_opened``: the
    key of each booking a tap opens (S083)."""

    def opened(e: OpenedEvent) -> None:
        if on_opened is not None and e.key:
            on_opened(e.key)

    return PhoneNotifier(EscaleNotify(on_opened=opened))


def phone_reminders(notifier: Any) -> Any:
    """The phone's reminder planner, on the notifier's own service."""
    return PhoneReminders(notifier.service)
