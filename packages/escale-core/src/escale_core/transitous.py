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
import contextlib
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from typing import Any, Literal
from urllib.parse import urlencode
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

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

Reason = Literal["off", "flight", "not trackable", "not covered", "offline", "no time"]
LONG_DISTANCE = "HIGHSPEED_RAIL,LONG_DISTANCE,NIGHT_RAIL"
"""Asked first for a train known by its day (S089): a big station's suburban trains
would fill the pages before its long-distance ones."""
DAY_PAGES = 4
"""At most this many ``stoptimes`` requests to find a train known by its day."""
DAY_STARTS = timedelta(hours=2)
"""The day's search starts this long before its midnight UTC: Western Europe's local
midnight (S089)."""
Fetch = Callable[[str, dict[str, str]], Any]


def _get(url: str, headers: dict[str, str]) -> Any:
    return http.get_json(url, headers)


@dataclass(frozen=True)
class Stop:
    """One end of the trip, as Transitous sees it now."""

    scheduled: datetime | None
    expected: datetime | None
    platform: str | None
    zone: str | None = None
    """The stop's time zone (IANA), as Transitous gives it (S089)."""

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
class Found:
    """A train or bus looked up by its number (S091): where it leaves, and the stops
    after it, each with its name, its point and its time (arrival, else departure)."""

    departure: Stop
    later: tuple[tuple[Call, float | None, float | None], ...]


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


def kept(live: Live) -> dict[str, Any] | None:
    """What a train's live data leaves once it is over (S093): its two ends and whether
    it was cancelled, as JSON; ``None`` for a train Transitous did not follow."""
    if not live.tracked:
        return None

    def end(stop: Stop | None) -> dict[str, Any] | None:
        if stop is None:
            return None
        return {
            "scheduled": stop.scheduled.isoformat() if stop.scheduled else None,
            "expected": stop.expected.isoformat() if stop.expected else None,
            "platform": stop.platform,
            "zone": stop.zone,
        }

    found: dict[str, Any] = {"departure": end(live.departure), "arrival": end(live.arrival)}
    if live.cancelled:
        found["cancelled"] = True
    return found


def from_kept(data: object) -> Live | None:
    """The live data :func:`kept` wrote, read back; ``None`` if it is not that."""
    if not isinstance(data, Mapping):
        return None

    def end(value: object) -> Stop | None:
        if not isinstance(value, Mapping):
            return None
        platform, zone = value.get("platform"), value.get("zone")
        return Stop(
            _time(value.get("scheduled")),
            _time(value.get("expected")),
            platform if isinstance(platform, str) else None,
            zone if isinstance(zone, str) else None,
        )

    return Live(
        True,
        departure=end(data.get("departure")),
        arrival=end(data.get("arrival")),
        cancelled=data.get("cancelled") is True,
    )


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
    """A train's number, its leading zeros dropped: tickets write "08905" (S089)."""
    found = re.findall(r"\d+", value) if isinstance(value, str) else []
    return (found[-1].lstrip("0") or "0") if found else None


def _numbers(departure: Mapping[str, Any]) -> set[str | None]:
    """The numbers a departure goes by: its trip's short name and display name; when
    neither has a digit, as in TER BreizhGo's feed ("Nantes - Le Croisic"), the runs of
    4 to 6 digits in its trip id ("…_OCESN858091F12859767"), past its date."""
    names = (departure.get("tripShortName"), departure.get("displayName"))
    found = {_digits(n) for n in names}
    if found - {None}:
        return found
    trip_id = departure.get("tripId")
    runs = re.findall(r"\d+", trip_id) if isinstance(trip_id, str) else []
    return {run.lstrip("0") for run in runs if 4 <= len(run) <= 6}


def _stop(place: Mapping[str, Any], end: str) -> Stop:
    zone = place.get("tz")
    return Stop(
        scheduled=_time(place.get(f"scheduled{end}")),
        expected=_time(place.get(end.lower())),
        platform=place.get("track") if isinstance(place.get("track"), str) else None,
        zone=zone if isinstance(zone, str) else None,
    )


def _local_date(moment: datetime, zone: object) -> date:
    try:
        return moment.astimezone(ZoneInfo(zone)).date() if isinstance(zone, str) else moment.date()
    except (ValueError, ZoneInfoNotFoundError):
        return moment.date()


def _booked_day(trip: Mapping[str, Any]) -> date | None:
    """KItinerary's ``departureDay``, for a booking with no time (S080)."""
    value = trip.get("departureDay")
    try:
        return date.fromisoformat(str(value)[:10]) if value else None
    except ValueError:
        return None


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
    _missed: set[tuple[str, str, str]] = field(default_factory=set)
    """Trains looked for on their day and not found (S090): not asked again."""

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

    async def _trip_on_day(self, stop_id: str, day: date, number: str, modes: str) -> str | None:
        """The trip whose number is ``number`` leaving ``stop_id`` on ``day`` (S089):
        long-distance trains first, then every one of the booking's modes, following
        MOTIS's pages while the day lasts, at most ``DAY_PAGES`` requests in all."""
        starts = datetime.combine(day, datetime.min.time(), UTC) - DAY_STARTS
        asked = 0
        for mode in dict.fromkeys([LONG_DISTANCE, modes] if "RAIL" in modes else [modes]):
            cursor: str | None = None
            while asked < DAY_PAGES:
                query = {"stopId": stop_id, "n": "100", "radius": str(RADIUS_M), "mode": mode}
                query.update({"pageCursor": cursor} if cursor else {"time": _utc(starts)})
                found = _m(await self._ask("stoptimes", **query))
                asked += 1
                past = False
                for departure in found.get("stopTimes") or ():
                    place = _m(_m(departure).get("place"))
                    scheduled = _time(place.get("scheduledDeparture"))
                    if scheduled is None:
                        continue
                    local = _local_date(scheduled, place.get("tz"))
                    past = past or local > day
                    trip_id = departure.get("tripId")
                    found_it = local == day and number in _numbers(_m(departure))
                    if found_it and isinstance(trip_id, str):
                        return trip_id
                next_cursor = found.get("nextPageCursor")
                if past or not isinstance(next_cursor, str):
                    break
                cursor = next_cursor
        return None

    async def _trip_id(self, r: ExtractedReservation) -> str | None:
        dep_key, _, number_key, modes = _MODES[r.type]
        trip = _m(r.raw.get("reservationFor"))
        leaves = _time(trip.get("departureTime"))
        stop_id = await self._stop_id(_m(trip.get(dep_key)))
        if stop_id is None:
            return None
        if leaves is None:  # S089: known by its day and its number only
            day, number = _booked_day(trip), _digits(trip.get(number_key))
            if day is None or number is None:
                return None
            return await self._trip_on_day(stop_id, day, number, modes)
        found = await self._ask(
            "stoptimes",
            stopId=stop_id,
            time=_utc(leaves - BEFORE),
            n="30",
            radius=str(RADIUS_M),
            mode=modes,
        )
        number = _digits(trip.get(number_key))
        for departure in _m(found).get("stopTimes") or ():  # its number at its time
            if not isinstance(departure, Mapping):
                continue
            scheduled = _time(_m(departure.get("place")).get("scheduledDeparture"))
            if scheduled != leaves:
                continue
            if number is not None and number not in _numbers(departure):
                continue
            trip_id = departure.get("tripId")
            if isinstance(trip_id, str):
                return trip_id
        if number is None:
            return None
        # S090: its number on its day, at another time than booked: a wrong time; looked
        # for once per run, not at every refresh
        day = _local_date(leaves, None)
        key = (stop_id, day.isoformat(), number)
        if key in self._missed:
            return None
        found_id = await self._trip_on_day(stop_id, day, number, modes)
        if found_id is None:
            self._missed.add(key)
        return found_id

    async def look_up(
        self, number: str, day: date, station: Mapping[str, Any], bus: bool = False
    ) -> Found | None:
        """The train (or ``bus``) with ``number`` leaving ``station`` on ``day``
        (S091); ``None`` when there is none. Raises ``OSError`` for the network and
        ``PermissionError`` while the source is off."""
        if not self.allowed():
            raise PermissionError("live trains are off")
        digits = _digits(number)
        stop_id = await self._stop_id(station)
        if digits is None or stop_id is None:
            return None
        modes = "BUS,COACH" if bus else "RAIL"
        try:
            trip_id = await self._trip_on_day(stop_id, day, digits, modes)
            if trip_id is None:
                return None
            found = await self._ask("trip", tripId=trip_id)
        except ValueError as error:
            raise OSError(str(error)) from error
        legs = _m(found).get("legs")
        leg = _m(legs[0]) if isinstance(legs, list) and legs else {}
        stops = [
            _m(leg.get("from")),
            *map(_m, leg.get("intermediateStops") or ()),
            _m(leg.get("to")),
        ]
        first = _nearest(station, stops[:-1])
        first = 0 if first is None else first
        later = tuple(
            (
                _call(p),
                float(p["lat"]) if isinstance(p.get("lat"), int | float) else None,
                float(p["lon"]) if isinstance(p.get("lon"), int | float) else None,
            )
            for p in stops[first + 1 :]
        )
        return Found(_stop(stops[first], "Departure"), later) if later else None

    async def live(self, r: ExtractedReservation) -> Live:
        """The booking's live data; never raises for the network or a miss."""
        if r.type == "FlightReservation":
            return Live(False, "flight")
        if not trackable(r):
            return Live(False, "not trackable")
        if not self.allowed():
            return Live(False, "off")
        if not _timed_or_numbered(r):
            return Live(False, "no time")  # nothing to match on: nothing is asked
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


def _timed_or_numbered(r: ExtractedReservation) -> bool:
    _, _, number_key, _ = _MODES[r.type]
    trip = _m(r.raw.get("reservationFor"))
    if _time(trip.get("departureTime")) is not None:
        return True
    return _booked_day(trip) is not None and _digits(trip.get(number_key)) is not None


def with_times(r: ExtractedReservation, live: Live) -> dict[str, Any] | None:
    """``r``'s JSON-LD with the times it lacks, from the timetable of the trip found
    (S089), at each stop's own offset; ``None`` when it has them or none was found.
    Times the booking has are kept."""
    trip = dict(_m(r.raw.get("reservationFor")))
    filled = False
    for key, stop in (("departureTime", live.departure), ("arrivalTime", live.arrival)):
        if _time(trip.get(key)) is not None or stop is None or stop.scheduled is None:
            continue
        moment = stop.scheduled
        with contextlib.suppress(ValueError, ZoneInfoNotFoundError):
            moment = moment.astimezone(ZoneInfo(stop.zone)) if stop.zone else moment
        trip[key] = moment.isoformat()
        filled = True
    if not filled or not live.tracked:
        return None
    return {**r.raw, "reservationFor": trip}


LATE = timedelta(minutes=1)
"""A booked time this far from the timetable is a different time (S090)."""


def _at(stop: Stop) -> datetime | None:
    """The timetable's time at a stop, at the stop's own offset."""
    moment = stop.scheduled
    if moment is not None:
        with contextlib.suppress(ValueError, ZoneInfoNotFoundError):
            moment = moment.astimezone(ZoneInfo(stop.zone)) if stop.zone else moment
    return moment


def timetable_differs(
    r: ExtractedReservation, live: Live
) -> tuple[datetime | None, datetime | None] | None:
    """The timetable's departure and arrival when one of the booking's times is not
    theirs (S090), ``None`` when both are or nothing was found. A delay is not a wrong
    time: only the timetable's times are compared, never the expected ones."""
    if not live.tracked or live.cancelled:
        return None
    trip = _m(r.raw.get("reservationFor"))
    found: list[datetime | None] = []
    differs = False
    for key, stop in (("departureTime", live.departure), ("arrivalTime", live.arrival)):
        booked = _time(trip.get(key))
        timetable = _at(stop) if stop is not None else None
        found.append(timetable)
        if booked is not None and timetable is not None and abs(booked - timetable) >= LATE:
            differs = True
    return (found[0], found[1]) if differs else None


def with_timetable(r: ExtractedReservation, live: Live) -> dict[str, Any] | None:
    """``r``'s JSON-LD with the timetable's departure and arrival in place of its own
    (S090): what "Use These Times" writes; ``None`` when there is nothing to change."""
    times = timetable_differs(r, live)
    if times is None:
        return None
    trip = dict(_m(r.raw.get("reservationFor")))
    for key, moment in zip(("departureTime", "arrivalTime"), times, strict=True):
        if moment is not None:
            trip[key] = moment.isoformat()
    return {**r.raw, "reservationFor": trip}


def with_platforms(r: ExtractedReservation, live: Live) -> dict[str, Any] | None:
    """``r``'s JSON-LD with the departure and arrival platforms Transitous gives, where
    the booking has none or another one (S092); ``None`` when there is nothing to write."""
    if not live.tracked:
        return None
    trip = dict(_m(r.raw.get("reservationFor")))
    changed = False
    for key, stop in (("departurePlatform", live.departure), ("arrivalPlatform", live.arrival)):
        given = stop.platform.strip() if stop is not None and stop.platform else ""
        booked = trip.get(key)
        if given and (not isinstance(booked, str) or booked.strip() != given):
            trip[key] = given
            changed = True
    return {**r.raw, "reservationFor": trip} if changed else None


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
