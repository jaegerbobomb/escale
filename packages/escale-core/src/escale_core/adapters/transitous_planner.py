"""Transitous as a ``JourneyPlanner`` (S042a, ADR-0014).

MOTIS 2's ``plan`` (``https://api.transitous.org/api/v1/plan``, answered on 2026-12-08)
between the two stations' coordinates; a station without coordinates is found by name
first (``geocode``), once per run. The terms ask every request to name the app
(``sources.user_agent``). Walks to and from the platforms are left out of the rides.

Only this module knows MOTIS's shapes: another provider is another adapter.
"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlencode

from escale_core.connections import (
    Journey,
    Mode,
    Place,
    PlannerBusy,
    PlannerUnreachable,
    Query,
    Ride,
    Stop,
)
from escale_core.importer import parse_datetime
from escale_core.sources import user_agent
from escale_core.transitous import API, Fetch, _get

_MODES: dict[Mode, str] = {"train": "RAIL", "bus": "BUS,COACH", "local": "TRANSIT"}
"""Our modes -> MOTIS's transit modes (``RAIL`` holds every kind of train)."""
_RIDES: dict[str, Mode] = {
    "RAIL": "train",
    "HIGHSPEED_RAIL": "train",
    "LONG_DISTANCE": "train",
    "NIGHT_RAIL": "train",
    "REGIONAL_FAST_RAIL": "train",
    "REGIONAL_RAIL": "train",
    "SUBURBAN": "train",
    "BUS": "bus",
    "COACH": "bus",
}
_STREET = {"WALK", "BIKE", "CAR", "RENTAL", "CAR_PARKING", "FLEX", "ODM"}
"""Legs that are no ride: walks and the like; kept as walks for the town's transport."""
_KINDS = {"SUBWAY": "metro", "TRAM": "tram", "BUS": "bus", "COACH": "bus", "FERRY": "ferry"}
"""MOTIS's modes -> a ride's kind, for the town's transport (S043d); a train else."""
JOURNEYS = 6
"""How many journeys MOTIS is asked for at least."""


def _utc(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _m(value: object) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _stop(place: Mapping[str, Any], at: object) -> Stop:
    moment = parse_datetime(at) if isinstance(at, str) else None
    if moment is None:
        raise ValueError("a leg without its time")
    return Stop(str(place.get("name") or ""), moment)


def _ride(leg: Mapping[str, Any], local: bool = False) -> Ride | None:
    """A leg as a ride; with ``local`` (S043d), a walk as a ride too, and the town's
    lines named with their kind."""
    mode = leg.get("mode")
    if not isinstance(mode, str):
        return None
    if mode in _STREET:
        if not local or mode != "WALK":
            return None
        return Ride(
            mode="walk",
            name="",
            origin=_stop(_m(leg.get("from")), leg.get("startTime")),
            destination=_stop(_m(leg.get("to")), leg.get("endTime")),
        )
    name = next(
        (
            v
            for v in (leg.get("displayName"), leg.get("routeShortName"), leg.get("tripShortName"))
            if isinstance(v, str) and v.strip()
        ),
        mode.replace("_", " ").title(),
    )
    return Ride(
        mode="local" if local else _RIDES.get(mode, "other"),
        name=name.strip(),
        kind=_KINDS.get(mode, "train") if local else "",
        origin=_stop(_m(leg.get("from")), leg.get("startTime")),
        destination=_stop(_m(leg.get("to")), leg.get("endTime")),
        cancelled=bool(leg.get("cancelled")),
    )


def _journeys(found: Any, local: bool = False) -> list[Journey]:
    """The answer's journeys; with ``local``, the walk all the way too (``direct``)."""
    itineraries = _m(found).get("itineraries")
    if not isinstance(itineraries, list):
        raise ValueError("no itineraries in the answer")
    direct = _m(found).get("direct")
    if local and isinstance(direct, list):
        itineraries = [*itineraries, *direct]
    journeys: list[Journey] = []
    for itinerary in itineraries:
        legs = _m(itinerary).get("legs") or ()
        rides = [r for leg in legs if (r := _ride(_m(leg), local))]
        if rides:
            journeys.append(Journey(tuple(rides)))
    return journeys


@dataclass
class TransitousPlanner:
    """``fetch`` is for the tests."""

    fetch: Fetch = _get
    _points: dict[str, tuple[float, float]] = field(default_factory=dict)

    async def _ask(self, endpoint: str, **query: str) -> Any:
        url = API + endpoint + "?" + urlencode(query)
        headers = {"User-Agent": user_agent(), "Accept": "application/json"}
        return await asyncio.to_thread(self.fetch, url, headers)

    async def _point(self, place: Place) -> str:
        point = place.point or self._points.get(place.name)
        if point is None:
            found = await self._ask("geocode", text=place.name, type="STOP")
            first = _m(found[0]) if isinstance(found, list) and found else {}
            lat, lon = first.get("lat"), first.get("lon")
            if not isinstance(lat, int | float) or not isinstance(lon, int | float):
                raise ValueError(f"{place.name} is not known")
            point = self._points[place.name] = (float(lat), float(lon))
        return f"{point[0]:.4f},{point[1]:.4f}"

    async def plan(self, query: Query) -> list[Journey]:
        local = "local" in query.modes
        try:
            asked = {
                "fromPlace": await self._point(query.origin),
                "toPlace": await self._point(query.destination),
                "time": _utc(query.after),
                "transitModes": ",".join(_MODES[m] for m in sorted(query.modes)),
                "numItineraries": str(JOURNEYS),
            }
            if query.arrive_by:  # S043d: arriving by that time
                asked["arriveBy"] = "true"
            found = await self._ask("plan", **asked)
            return _journeys(found, local)
        except OSError as error:
            if "429" in str(error):
                raise PlannerBusy from error
            raise PlannerUnreachable from error
        except ValueError as error:
            raise PlannerUnreachable from error
