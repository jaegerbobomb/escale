"""The ticket at hand in a notification while it is about to be needed (S083).

A pure function of the bookings and the time: for each booking with a ticket, a lasting
notice from shortly before it starts until it ends, which opens the ticket in Escale.
The phone plans them with the departure reminders (S041d, ``ReminderPlanner``): Android
shows each at its time and removes it at its end, Escale running or not.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from escale_core.extraction import ExtractedReservation
from escale_core.i18n import tr
from escale_core.reminders import AHEAD, BEFORE, name
from escale_core.stays import cancelled
from escale_core.trips import span

EVENT_BEFORE = timedelta(hours=1)
"""An event or a visit: its ticket an hour before it starts."""
EVENT_LASTS = timedelta(hours=3)
"""An event without an end is taken to last this long."""


@dataclass(frozen=True)
class TicketNotice:
    key: str
    """The booking it opens, as the shell names it (``segment_ref``)."""
    start: datetime
    end: datetime
    title: str
    body: str


def _m(value: object) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _seat(r: ExtractedReservation) -> str:
    seat = _m(_m(r.raw.get("reservedTicket")).get("ticketedSeat"))
    coach, number = seat.get("seatSection"), seat.get("seatNumber")
    if isinstance(coach, str) and isinstance(number, str):
        return tr("Coach {coach}, seat {seat}").format(coach=coach, seat=number)
    return tr("Seat {seat}").format(seat=number) if isinstance(number, str) else ""


def _title(r: ExtractedReservation) -> str:
    if r.type == "EventReservation":
        event = _m(r.raw.get("reservationFor")).get("name")
        if isinstance(event, str) and event.strip():
            return event.strip()
        return tr("Your event")
    return name(r)


def ticket_notices(
    bookings: Sequence[ExtractedReservation],
    now: datetime,
    has_ticket: Callable[[ExtractedReservation], bool],
    key: Callable[[ExtractedReservation], str],
    expected: Callable[[ExtractedReservation], datetime | None] | None = None,
) -> list[TicketNotice]:
    """The notices of the tickets needed in the next ``AHEAD`` and not over yet, by
    start; ``expected``: a departure as last known live (a delay)."""
    found: list[TicketNotice] = []
    for r in bookings:
        before = BEFORE.get(r.type) or (EVENT_BEFORE if r.type == "EventReservation" else None)
        timing = span(r)
        if before is None or timing is None or cancelled(r) or not has_ticket(r):
            continue
        starts, ends = timing
        late = expected(r) if expected is not None else None
        if late is not None:
            ends, starts = ends + (late - starts), late
        if ends == starts:
            ends = starts + (EVENT_LASTS if r.type == "EventReservation" else before)
        if ends <= now or starts > now + AHEAD:
            continue
        body = _seat(r) or (
            tr("From {place}").format(place=r.departure.name)
            if r.departure and r.departure.name
            else ""
        )
        found.append(TicketNotice(key(r), max(starts - before, now), ends, _title(r), body))
    return sorted(found, key=lambda n: n.start)
