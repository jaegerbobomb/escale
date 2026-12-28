"""From home to the first train, and back (S043d), through the journey planner port.

A trip's ends are its first train or bus departure and its last arrival, at stations
with their points. ``transfer`` asks the planner (ADR-0014: gated by the user's source,
cached, limited) for the town's transport between the home place (S043c) and such a
station: arriving 10 minutes before the departure, as late as possible; leaving after
the arrival, as early as possible.
"""

from __future__ import annotations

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
from escale_core.importer import parse_datetime
from escale_core.replacement import replaced
from escale_core.stays import cancelled

Kind = Literal["from_home", "home"]
MARGIN = timedelta(minutes=10)
"""How long before a departure the way from home arrives at the station."""
NEAR_KM = 50
"""A station further from home than this is in another town: no way from or to home."""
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
    at: datetime
    """``from_home``: when to be at the station by; ``home``: when the train arrives."""


@dataclass(frozen=True)
class Transfer:
    end: End
    journey: Journey | None = None
    reason: Reason | None = None
    """Why nothing was asked or answered; ``None`` with no journey: none was found."""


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


async def transfer(end: End, home: HomePlace, planner: JourneyPlanner) -> Transfer:
    """The way between home and ``end``'s station, or why there is none."""
    here = Place(home.name, (home.lat, home.lon))
    to_station = end.kind == "from_home"
    query = Query(
        here if to_station else end.station,
        end.station if to_station else here,
        end.at,
        frozenset({"local"}),
        arrive_by=to_station,
    )
    try:
        found = await planner.plan(query)
    except PlannerOff:
        return Transfer(end, reason="off")
    except PlannerBusy:
        return Transfer(end, reason="busy")
    except PlannerError:
        return Transfer(end, reason="offline")
    usable = [j for j in found if j.rides and not j.cancelled]
    if to_station:
        fits = [j for j in usable if j.arrival <= end.at]
        best = max(fits, key=lambda j: (j.departure, -j.duration), default=None)
    else:
        fits = [j for j in usable if j.departure >= end.at]
        best = min(fits, key=lambda j: (j.departure, j.duration), default=None)
    return Transfer(end, best)
