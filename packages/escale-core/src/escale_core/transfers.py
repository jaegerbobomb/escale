"""From home to the first train, and back (S043d), and between two places of a trip
(S043e), through the journey planner port.

A trip's ends are its first train or bus departure and its last arrival, at stations
with their points. ``transfer`` asks the planner (ADR-0014: gated by the user's source,
cached, limited) for the town's transport between the home place (S043c) and such a
station: arriving 10 minutes before the departure, as late as possible; leaving after
the arrival, as early as possible. Between two places of a trip (S043e): after an
arrival, leaving at its time; before a departure, arriving 10 minutes ahead; before a
check-in or an event, arriving at its time.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal

from escale_core.connections import (
    Journey,
    JourneyPlanner,
    Place,
    PlannerBusy,
    PlannerError,
    PlannerOff,
    Query,
    Reason,
)
from escale_core.extraction import ExtractedReservation
from escale_core.geo import coordinates
from escale_core.home_place import HomePlace
from escale_core.i18n import N_
from escale_core.importer import parse_datetime
from escale_core.replacement import replaced
from escale_core.stays import cancelled

Kind = Literal["from_home", "home", "between"]
MARGIN = timedelta(minutes=10)
"""How long before a departure the way from home arrives at the station."""
NEAR_KM = 50
"""A station further from home than this is in another town: no way from or to home."""
APART_KM = 0.3
"""Two places closer than this are next door: no way between them (S043e)."""
_ENDS = {
    "TrainReservation": ("departureStation", "arrivalStation"),
    "BusReservation": ("departureBusStop", "arrivalBusStop"),
}


@dataclass(frozen=True)
class End:
    """Where a way from or to home meets the trip."""

    kind: Kind
    reservation: ExtractedReservation
    station: Place
    """Where the way goes to, or, for ``home``, comes from."""
    at: datetime
    """``from_home``: when to be at the station by; ``home``: when the train arrives."""
    origin: Place | None = None
    """``between`` (S043e): where the way starts."""
    part: str | None = None
    """``between``: the element the way leads to is this part of ``reservation``."""
    arrive_by: bool | None = None
    """``between``: whether ``at`` is when to arrive by, else when to leave from."""


KINDS = {
    "metro": N_("Metro"),
    "tram": N_("Tram"),
    "bus": N_("Bus"),
    "ferry": N_("Ferry"),
    "train": N_("Train"),
}
"""A town line's kind, said before its name: "Metro 1" (S043d)."""


@dataclass(frozen=True)
class LeaveHome:
    """When to leave home for a trip's first train, and the first line taken (S098)."""

    leave: datetime
    kind: str = ""
    """The first line's kind (``KINDS``); empty when the way is a walk only."""
    name: str = ""
    at: datetime | None = None
    """When the first line leaves."""

    def to_json(self) -> dict[str, str]:
        found = {"leave": self.leave.isoformat(), "kind": self.kind, "name": self.name}
        return found | ({"at": self.at.isoformat()} if self.at is not None else {})

    @classmethod
    def from_json(cls, data: object) -> LeaveHome | None:
        saved = _m(data)
        leave = parse_datetime(saved.get("leave"))
        if leave is None:
            return None
        kind, name = saved.get("kind"), saved.get("name")
        return cls(
            leave,
            kind if isinstance(kind, str) else "",
            name if isinstance(name, str) else "",
            parse_datetime(saved.get("at")),
        )


@dataclass(frozen=True)
class Transfer:
    end: End
    journey: Journey | None = None
    reason: Reason | None = None
    """Why nothing was asked or answered; ``None`` with no journey: none was found."""

    def leave_home(self) -> LeaveHome | None:
        """When to leave home, for a way from home that was found (S098)."""
        if self.end.kind != "from_home" or self.journey is None:
            return None
        first = next((r for r in self.journey.rides if r.mode != "walk"), None)
        if first is None:
            return LeaveHome(self.journey.departure)
        return LeaveHome(self.journey.departure, first.kind, first.name, first.origin.at)


def _m(value: object) -> Mapping[str, object]:
    return value if isinstance(value, Mapping) else {}


def _end(r: ExtractedReservation, kind: Kind) -> End | None:
    keys = _ENDS.get(r.type)
    if keys is None or cancelled(r) or replaced(r):
        return None
    trip = _m(r.raw.get("reservationFor"))
    station = _m(trip.get(keys[0] if kind == "from_home" else keys[1]))
    when = trip.get("departureTime" if kind == "from_home" else "arrivalTime")
    moment = parse_datetime(when) if isinstance(when, str) else None
    point = coordinates(station)
    name = station.get("name")
    if moment is None or point is None or not isinstance(name, str) or not name.strip():
        return None
    at = moment - MARGIN if kind == "from_home" else moment
    return End(kind, r, Place(name.strip(), point), at)


def _time(r: ExtractedReservation, key: str) -> datetime | None:
    """When a train or bus leaves or arrives; ``None`` for anything else, or one called
    off or replaced."""
    if r.type not in _ENDS or cancelled(r) or replaced(r):
        return None
    when = _m(r.raw.get("reservationFor")).get(key)
    return parse_datetime(when) if isinstance(when, str) else None


def _km(a: tuple[float, float], b: tuple[float, float]) -> float:
    """The great-circle distance, in kilometres."""
    (lat1, lon1), (lat2, lon2) = (tuple(map(math.radians, p)) for p in (a, b))
    h = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    )
    return 2 * 6371 * math.asin(math.sqrt(h))


def home_ends(
    reservations: Sequence[ExtractedReservation], home: HomePlace | None = None
) -> list[End]:
    """The trip's first departure and last arrival by train or bus, where a way from or
    to home meets it; none at an end whose station has no point, or, given ``home``, is
    more than ``NEAR_KM`` from it."""
    ends: list[End] = []
    for kind, key, pick in (("from_home", "departureTime", min), ("home", "arrivalTime", max)):
        timed = [(t, r) for r in reservations if (t := _time(r, key)) is not None]
        if timed:
            found = _end(pick(timed, key=lambda tr: tr[0])[1], kind)  # type: ignore[arg-type]
            if found is not None:
                ends.append(found)
    if home is None:
        return ends
    here = (home.lat, home.lon)
    return [e for e in ends if e.station.point and _km(here, e.station.point) <= NEAR_KM]


_TRANSPORT = {
    "TrainReservation": ("departureStation", "arrivalStation"),
    "BusReservation": ("departureBusStop", "arrivalBusStop"),
}


def _place(value: object) -> Place | None:
    place = _m(value)
    name, point = place.get("name"), coordinates(place)
    if not isinstance(name, str) or not name.strip() or point is None:
        return None
    return Place(name.strip(), point)


@dataclass(frozen=True)
class _Element:
    """A timeline element, as the way between places sees it (S043e)."""

    r: ExtractedReservation
    part: str | None
    starts: datetime
    into: Place | None
    """Where the element begins."""
    out: Place | None
    """Where it ends."""
    ends: datetime
    departure: bool = False
    arrival: bool = False


def _elements(reservations: Sequence[ExtractedReservation]) -> list[_Element]:
    found: list[_Element] = []
    for r in reservations:
        if cancelled(r) or replaced(r):
            continue
        trip = _m(r.raw.get("reservationFor"))
        if r.type in _TRANSPORT:
            leaves, arrives = _time(r, "departureTime"), _time(r, "arrivalTime")
            keys = _TRANSPORT[r.type]
            if leaves is not None:
                found.append(
                    _Element(
                        r,
                        None,
                        leaves,
                        _place(trip.get(keys[0])),
                        _place(trip.get(keys[1])),
                        arrives or leaves,
                        departure=True,
                        arrival=arrives is not None,
                    )
                )
        elif r.type == "LodgingReservation":
            hotel = _place(trip)
            checkin = parse_datetime(r.raw.get("checkinTime"))
            checkout = parse_datetime(r.raw.get("checkoutTime"))
            if checkin is not None:
                found.append(_Element(r, None, checkin, hotel, hotel, checkin))
            if checkout is not None:
                found.append(_Element(r, "checkout", checkout, hotel, hotel, checkout))
        elif r.type in ("EventReservation", "FoodEstablishmentReservation"):
            venue = _place(trip.get("location")) or _place(trip)
            start = parse_datetime(trip.get("startDate") or r.raw.get("startTime"))
            if start is not None:
                end = parse_datetime(trip.get("endDate")) or start
                found.append(_Element(r, None, start, venue, venue, end))
    return sorted(found, key=lambda e: e.starts)


def between_ends(reservations: Sequence[ExtractedReservation]) -> list[End]:
    """The ways between two consecutive elements of a trip in places more than
    ``APART_KM`` apart, both with their points (S043e); none back to a check-out."""
    ends: list[End] = []
    shown = _elements(reservations)
    for a, b in itertools.pairwise(shown):
        if b.part == "checkout" or a.out is None or b.into is None:
            continue
        if a.out.point is None or b.into.point is None:
            continue
        if _km(a.out.point, b.into.point) <= APART_KM:
            continue
        if b.departure:
            at, arrive_by = b.starts - MARGIN, True
        elif a.arrival:
            at, arrive_by = a.ends, False
        else:
            at, arrive_by = b.starts, True
        ends.append(End("between", b.r, b.into, at, a.out, b.part, arrive_by))
    return ends


async def transfer(end: End, home: HomePlace | None, planner: JourneyPlanner) -> Transfer:
    """The way between home and ``end``'s station, or between ``end``'s two places
    (S043e), or why there is none."""
    if end.kind == "between" and end.origin is not None:
        origin, destination = end.origin, end.station
        arrive_by = bool(end.arrive_by)
    elif home is not None:
        here = Place(home.name, (home.lat, home.lon))
        arrive_by = end.kind == "from_home"
        origin, destination = (here, end.station) if arrive_by else (end.station, here)
    else:
        return Transfer(end)
    query = Query(origin, destination, end.at, frozenset({"local"}), arrive_by=arrive_by)
    try:
        found = await planner.plan(query)
    except PlannerOff:
        return Transfer(end, reason="off")
    except PlannerBusy:
        return Transfer(end, reason="busy")
    except PlannerError:
        return Transfer(end, reason="offline")
    usable = [j for j in found if j.rides and not j.cancelled]
    if arrive_by:
        fits = [j for j in usable if j.arrival <= end.at]
        best = max(fits, key=lambda j: (j.departure, -j.duration), default=None)
    else:
        fits = [j for j in usable if j.departure >= end.at]
        best = min(fits, key=lambda j: (j.departure, j.duration), default=None)
    return Transfer(end, best)
