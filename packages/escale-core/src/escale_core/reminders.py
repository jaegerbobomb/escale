"""Reminders before each departure, planned on the phone (S041d).

A pure function of the bookings and the time: what to remind, and when. The phone shows
them at their time, Escale running or not (the ``ReminderPlanner`` port; Android's
adapter is in the app). A cancelled booking, a replaced one (S042b) included, has none.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Protocol

from escale_core.extraction import ExtractedReservation
from escale_core.i18n import N_, tr
from escale_core.importer import parse_datetime
from escale_core.stays import cancelled
from escale_core.transfers import KINDS, LeaveHome

AHEAD = timedelta(days=7)
"""Departures further away are planned at a later refresh."""
BEFORE = {
    "FlightReservation": timedelta(hours=3),
    "TrainReservation": timedelta(minutes=30),
    "BusReservation": timedelta(minutes=30),
    "BoatReservation": timedelta(minutes=30),
}
"""How long before a departure its reminder comes."""
_NAMES = {
    "FlightReservation": N_("Your flight"),
    "TrainReservation": N_("Your train"),
    "BusReservation": N_("Your bus"),
    "BoatReservation": N_("Your ferry"),
}


@dataclass(frozen=True)
class Reminder:
    at: datetime
    title: str
    body: str
    key: str | None = None
    """The booking a tap opens (S083), as the shell names it."""


class ReminderPlanner(Protocol):
    async def plan(self, reminders: Sequence[Reminder], tickets: Sequence[Any] = ()) -> None:
        """Replace the reminders planned before with ``reminders``, and the tickets'
        notices (S083, ``ticket_notices.TicketNotice``) with ``tickets``; never raises."""
        ...


def _m(value: object) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _text(value: object) -> str | None:
    if isinstance(value, int | float) and not isinstance(value, bool):
        value = str(value)
    return value.strip() if isinstance(value, str) and value.strip() else None


def name(r: ExtractedReservation) -> str:
    """``TGV 6613``, ``AF 1080``, ``Your bus``."""
    trip = _m(r.raw.get("reservationFor"))
    if r.type == "FlightReservation":
        airline = _text(_m(trip.get("airline")).get("iataCode"))
        number = _text(trip.get("flightNumber"))
        found = " ".join(p for p in (airline, number) if p) or None
    elif r.type == "TrainReservation":
        found = _text(trip.get("trainNumber")) or _text(trip.get("trainName"))
    elif r.type == "BusReservation":
        found = _text(trip.get("busNumber")) or _text(trip.get("busName"))
    else:
        found = _text(trip.get("name"))
    return found or tr(_NAMES.get(r.type, N_("Your journey")))


def _where(r: ExtractedReservation) -> str:
    trip = _m(r.raw.get("reservationFor"))
    place = r.departure.name if r.departure and r.departure.name else None
    if r.type == "FlightReservation":
        code = _text(_m(trip.get("departureAirport")).get("iataCode"))
        terminal = _text(trip.get("departureTerminal"))
        place = place or code
        place = (
            tr("{place} terminal {terminal}").format(place=place, terminal=terminal)
            if place and terminal
            else place
        )
    else:
        platform = _text(trip.get("departurePlatform"))
        place = (
            tr("{place}, platform {platform}").format(place=place, platform=platform)
            if place and platform
            else place
        )
    return tr("From {place}").format(place=place) if place else ""


LEAVE_AHEAD = timedelta(minutes=5)
"""How long before the time to leave home its reminder comes (S098)."""


def _leave_home(what: str, home: LeaveHome, opens: str | None) -> Reminder:
    """ "Leave home for TGV 6613", "Metro 4 at 07:34" (S098)."""
    if home.kind and home.at is not None:
        line = f"{tr(KINDS.get(home.kind, N_('Train')))} {home.name}".strip()
        body = tr("{line} at {time}").format(line=line, time=f"{home.at:%H:%M}")
    else:
        body = tr("Leave at {time}").format(time=f"{home.leave:%H:%M}")
    title = tr("Leave home for {what}").format(what=what)
    return Reminder(home.leave - LEAVE_AHEAD, title, body, f"from_home:{opens}" if opens else None)


def reminders(
    bookings: Sequence[ExtractedReservation],
    now: datetime,
    expected: Callable[[ExtractedReservation], datetime | None] | None = None,
    key: Callable[[ExtractedReservation], str] | None = None,
    leaving: Callable[[ExtractedReservation], LeaveHome | None] | None = None,
) -> list[Reminder]:
    """The reminders of the departures in the next ``AHEAD``, still to come, by time.
    ``expected``: a departure's time as last known live (a delay), else the booked;
    ``leaving``: when to leave home for it (S098), reminded ``LEAVE_AHEAD`` before in
    place of the usual reminder, a tap opening the way from home."""
    found: list[Reminder] = []
    for r in bookings:
        before = BEFORE.get(r.type)
        booked = r.departure.time if r.departure else None
        if before is None or booked is None or cancelled(r):
            continue
        leaves = (expected(r) if expected is not None else None) or booked
        if not now < leaves <= now + AHEAD:
            continue
        what, opens = name(r), key(r) if key is not None else None
        home = leaving(r) if leaving is not None else None
        if home is not None and home.leave - LEAVE_AHEAD > now:
            found.append(_leave_home(what, home, opens))
        elif leaves - before > now:
            said = tr("{what} leaves at {time}").format(what=what, time=f"{leaves:%H:%M}")
            found.append(Reminder(leaves - before, said, _where(r), opens))
        at = _m(r.raw.get("reservationFor")).get("boardingTime")
        boarding = parse_datetime(at) if isinstance(at, str) else None
        if r.type == "FlightReservation" and boarding is not None and boarding > now:
            gate = _text(_m(r.raw.get("reservationFor")).get("departureGate"))
            found.append(
                Reminder(
                    boarding,
                    tr("{what}: boarding at {time}").format(what=what, time=f"{boarding:%H:%M}"),
                    tr("Gate {gate}").format(gate=gate) if gate else tr("Boarding starts"),
                    opens,
                )
            )
    return sorted(found, key=lambda m: m.at)
