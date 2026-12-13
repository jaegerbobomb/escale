"""A train's or bus's live data from Transitous (S040a, ADR-0005).

A source of S039, off until the user turns it on. Transitous runs MOTIS 2
(``https://api.transitous.org/api/``, checked on 2026-12-02); its terms ask every
request to name the app, its version and a contact (``sources.user_agent``).

A booking is matched once: the departure stop (``reverse-geocode`` on the station's
coordinates, else ``geocode`` on its name), then the departure whose scheduled time is
the booking's at that stop (``stoptimes``), with the booking's train number when it has
one. The trip found is kept, so a refresh asks ``trip`` only: one request per train.
"""

from __future__ import annotations

import asyncio
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any, Literal
from urllib.parse import urlencode

from escale_core import http
from escale_core.extraction import ExtractedReservation
from escale_core.geo import coordinates, distance_m
from escale_core.importer import parse_datetime
from escale_core.sources import user_agent

API = "https://api.transitous.org/api/v1/"
RADIUS_M = 300
"""How far from the departure stop ``stoptimes`` looks: a station's other stops."""
NEAR_M = 1500
"""How close a stop of the trip must be to the booking's arrival station."""
BEFORE = timedelta(minutes=5)
"""``stoptimes`` starts this long before the booked departure."""
_MODES = {
    "TrainReservation": ("departureStation", "arrivalStation", "trainNumber", "RAIL"),
    "BusReservation": ("departureBusStop", "arrivalBusStop", "busNumber", "BUS,COACH"),
}
"""Booking type -> (departure key, arrival key, number key, MOTIS modes)."""

Reason = Literal["off", "flight", "not trackable", "not covered", "offline"]
Fetch = Callable[[str, dict[str, str]], Any]


def _get(url: str, headers: dict[str, str]) -> Any:
    return http.get_json(url, headers)


@dataclass(frozen=True)
class Stop:
    """One end of the trip, as Transitous sees it now."""

    scheduled: datetime | None
    expected: datetime | None
    platform: str | None

    @property
    def delay(self) -> timedelta | None:
        if self.scheduled is None or self.expected is None:
            return None
        return self.expected - self.scheduled


@dataclass(frozen=True)
class Call:
    """A stop between the booking's departure and arrival (S085): when the train
    arrives there (else leaves, at a stop it only leaves from), by the timetable and now."""

    name: str
    at: Stop
    zone: str | None = None
    """The stop's time zone (IANA), as Transitous gives it: its times are shown there."""


@dataclass(frozen=True)
class Live:
    """A booking's live data, or why there is none (``reason``)."""

    tracked: bool
    reason: Reason | None = None
    departure: Stop | None = None
    arrival: Stop | None = None
    cancelled: bool = False
    real_time: bool = False
    """Whether Transitous has real-time data for the trip, not only its timetable."""
    stops: tuple[Call, ...] = ()
    """The stops between the booking's departure and arrival (S085), in order."""


def trackable(r: ExtractedReservation) -> bool:
    """A train or a bus: what Transitous can follow."""
    return r.type in _MODES


def _m(value: object) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _time(value: object) -> datetime | None:
    return parse_datetime(value) if isinstance(value, str) else None


def _utc(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _digits(value: object) -> str | None:
    found = re.findall(r"\d+", value) if isinstance(value, str) else []
    return found[-1] if found else None


def _stop(place: Mapping[str, Any], end: str) -> Stop:
    return Stop(
        scheduled=_time(place.get(f"scheduled{end}")),
        expected=_time(place.get(end.lower())),
        platform=place.get("track") if isinstance(place.get("track"), str) else None,
    )


@dataclass
class _Match:
    trip_id: str
    """MOTIS's trip id, asked again on each refresh."""


@dataclass
class Transitous:
    """Transitous's live data; ``fetch`` is for the tests."""

    fetch: Fetch = _get
    allowed: Callable[[], bool] = lambda: False
    _matches: dict[str, _Match] = field(default_factory=dict)

    async def _ask(self, endpoint: str, **query: str) -> Any:
        url = API + endpoint + "?" + urlencode(query)
        headers = {"User-Agent": user_agent(), "Accept": "application/json"}
        return await asyncio.to_thread(self.fetch, url, headers)

    async def _stop_id(self, station: Mapping[str, Any]) -> str | None:
        point = coordinates(station)
        if point is not None:
            found = await self._ask(
                "reverse-geocode", place=f"{point[0]:.4f},{point[1]:.4f}", type="STOP"
            )
        elif isinstance(station.get("name"), str):
            found = await self._ask("geocode", text=station["name"], type="STOP")
        else:
            return None
        first = found[0] if isinstance(found, list) and found else {}
        return first.get("id") if isinstance(first, Mapping) else None

    async def _trip_id(self, r: ExtractedReservation) -> str | None:
        dep_key, _, number_key, modes = _MODES[r.type]
        trip = _m(r.raw.get("reservationFor"))
        leaves = _time(trip.get("departureTime"))
        stop_id = await self._stop_id(_m(trip.get(dep_key)))
        if leaves is None or stop_id is None:
            return None
        found = await self._ask(
            "stoptimes",
            stopId=stop_id,
            time=_utc(leaves - BEFORE),
            n="30",
            radius=str(RADIUS_M),
            mode=modes,
        )
        number = _digits(trip.get(number_key))
        for departure in _m(found).get("stopTimes") or ():
            if not isinstance(departure, Mapping):
                continue
            scheduled = _time(_m(departure.get("place")).get("scheduledDeparture"))
            if scheduled != leaves:
                continue
            names = (departure.get("tripShortName"), departure.get("displayName"))
            if number is not None and number not in {_digits(n) for n in names}:
                continue
            trip_id = departure.get("tripId")
            if isinstance(trip_id, str):
                return trip_id
        return None

    async def live(self, r: ExtractedReservation) -> Live:
        """The booking's live data; never raises for the network or a miss."""
        if r.type == "FlightReservation":
            return Live(False, "flight")
        if not trackable(r):
            return Live(False, "not trackable")
        if not self.allowed():
            return Live(False, "off")
        key = repr(sorted(r.raw.items()))
        try:
            match = self._matches.get(key)
            if match is None:
                trip_id = await self._trip_id(r)
                if trip_id is None:
                    return Live(False, "not covered")
                match = self._matches[key] = _Match(trip_id)
            found = await self._ask("trip", tripId=match.trip_id)
        except (OSError, ValueError):
            return Live(False, "offline")
        return _read(r, found)


def _nearest(station: Mapping[str, Any], places: Sequence[Mapping[str, Any]]) -> int | None:
    """The index of the trip's stop that is ``station``: the nearest to its coordinates,
    else the one with its name; ``None`` when none is."""
    point = coordinates(station)
    if point is not None:
        near = [
            (distance_m(point[0], point[1], float(p["lat"]), float(p["lon"])), i)
            for i, p in enumerate(places)
            if isinstance(p.get("lat"), int | float) and isinstance(p.get("lon"), int | float)
        ]
        best = min(near, default=None)
        if best is not None and best[0] <= NEAR_M:
            return best[1]
    name = station.get("name")
    for i, p in enumerate(places):
        if isinstance(name, str) and str(p.get("name", "")).casefold() == name.casefold():
            return i
    return None


def _read(r: ExtractedReservation, found: Any) -> Live:
    legs = _m(found).get("legs")
    leg = _m(legs[0]) if isinstance(legs, list) and legs else {}
    if not leg:
        return Live(False, "not covered")
    stops = [_m(leg.get("from")), *map(_m, leg.get("intermediateStops") or ()), _m(leg.get("to"))]
    dep_key, arr_key, _, _ = _MODES[r.type]
    trip = _m(r.raw.get("reservationFor"))
    # the booking may board or leave at a stop along the trip
    first = _nearest(_m(trip.get(dep_key)), stops[:-1])
    first = 0 if first is None else first
    last = _nearest(_m(trip.get(arr_key)), stops[first + 1 :])
    departure, arrival = stops[first], stops[first + 1 + last] if last is not None else {}
    between = stops[first + 1 : first + 1 + last] if last is not None else []
    return Live(
        True,
        departure=_stop(departure, "Departure"),
        arrival=_stop(arrival, "Arrival") if arrival else None,
        cancelled=bool(leg.get("cancelled"))
        or bool(departure.get("cancelled"))
        or bool(arrival.get("cancelled")),
        real_time=bool(leg.get("realTime")),
        stops=tuple(_call(p) for p in between),
    )


def _call(place: Mapping[str, Any]) -> Call:
    at = _stop(place, "Arrival")
    if at.scheduled is None and at.expected is None:
        at = _stop(place, "Departure")
    zone = place.get("tz")
    return Call(str(place.get("name") or "?"), at, zone if isinstance(zone, str) else None)
