"""When the clock changes during a trip (S050): another time zone, or daylight saving.

KDE Itinerary shows both in its timeline. A journey that arrives at another UTC offset
than it left is a time zone change; a daylight saving transition while the traveller
stays in one place is a DST change. The place's time zone (IANA) comes from KItinerary's
``timezone`` on a date, else from the place's country when that country has a single
zone; without one, no DST marker is shown rather than a guessed one.
"""

from __future__ import annotations

import functools
import itertools
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from importlib import resources
from pathlib import Path
from typing import Any, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from escale_core import i18n
from escale_core.extraction import ExtractedReservation
from escale_core.i18n import tr
from escale_core.importer import parse_datetime

ClockKind = Literal["zone", "dst"]

_JOURNEYS: Mapping[str, tuple[str, str, str, str]] = {
    "TrainReservation": ("departureStation", "departureTime", "arrivalStation", "arrivalTime"),
    "FlightReservation": ("departureAirport", "departureTime", "arrivalAirport", "arrivalTime"),
    "BusReservation": ("departureBusStop", "departureTime", "arrivalBusStop", "arrivalTime"),
    "BoatReservation": (
        "departureBoatTerminal",
        "departureTime",
        "arrivalBoatTerminal",
        "arrivalTime",
    ),
}


@dataclass(frozen=True)
class ClockChange:
    at: datetime
    """When it happens, in the time of the place it happens in."""
    kind: ClockKind
    text: str


def _m(value: object) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


@functools.cache
def _country_zones() -> Mapping[str, tuple[str, ...]]:
    """Country code -> its time zones, from ``zone1970.tab`` (``tzdata``, else the
    system's); empty when neither is there."""
    text = ""
    try:
        text = resources.files("tzdata").joinpath("zoneinfo/zone1970.tab").read_text()
    except (ModuleNotFoundError, FileNotFoundError, OSError):
        system = Path("/usr/share/zoneinfo/zone1970.tab")
        text = system.read_text() if system.is_file() else ""
    zones: dict[str, list[str]] = {}
    for line in text.splitlines():
        if line.startswith("#") or not line.strip():
            continue
        fields = line.split("\t")
        if len(fields) >= 3:
            for country in fields[0].split(","):
                zones.setdefault(country, []).append(fields[2])
    return {country: tuple(found) for country, found in zones.items()}


def zone_of_country(country: str) -> str | None:
    """The time zone of a country that has only one; ``None`` otherwise."""
    found = _country_zones().get(country.strip().upper(), ())
    return found[0] if len(found) == 1 else None


def country_of(place: Mapping[str, Any]) -> str | None:
    """A place's country as KItinerary gives it: an ISO code or a name."""
    country = _m(place.get("address")).get("addressCountry")
    if isinstance(country, Mapping):
        country = country.get("identifier") or country.get("name")
    return country if isinstance(country, str) and country.strip() else None


def _town(place: Mapping[str, Any]) -> str | None:
    town = _m(place.get("address")).get("addressLocality") or place.get("name")
    return town if isinstance(town, str) and town.strip() else None


def _zone(moment: datetime | None, place: Mapping[str, Any]) -> ZoneInfo | None:
    """The place's time zone: the date's own (KItinerary's ``timezone``), else its
    country's when it has a single one."""
    if moment is not None and isinstance(moment.tzinfo, ZoneInfo):
        return moment.tzinfo
    country = country_of(place)
    name = zone_of_country(country) if country else None
    try:
        return ZoneInfo(name) if name else None
    except (ZoneInfoNotFoundError, ValueError):
        return None


def places(r: ExtractedReservation) -> list[tuple[datetime, Mapping[str, Any]]]:
    """Where the traveller is, and when, for one booking: a journey's two ends, a stay,
    a car's pick-up and drop-off, an event's venue. Times without an offset are left
    out."""
    raw = r.raw
    target = _m(raw.get("reservationFor"))
    pairs: list[tuple[object, Mapping[str, Any]]] = []
    if r.type in _JOURNEYS:
        start_place, start, end_place, end = _JOURNEYS[r.type]
        pairs = [
            (target.get(start), _m(target.get(start_place))),
            (target.get(end), _m(target.get(end_place))),
        ]
    elif r.type == "LodgingReservation":
        pairs = [(raw.get("checkinTime"), target), (raw.get("checkoutTime"), target)]
    elif r.type == "RentalCarReservation":
        pairs = [
            (raw.get("pickupTime"), _m(raw.get("pickupLocation"))),
            (raw.get("dropoffTime"), _m(raw.get("dropoffLocation"))),
        ]
    elif r.type == "EventReservation":
        place = _m(target.get("location"))
        pairs = [(target.get("startDate"), place), (target.get("endDate"), place)]
    else:
        pairs = [(raw.get("startTime") or target.get("startDate"), target)]
    found: list[tuple[datetime, Mapping[str, Any]]] = []
    for value, place in pairs:
        moment = parse_datetime(value)
        if moment is not None and moment.utcoffset() is not None:
            found.append((moment, place))
    return found


def _moments(r: ExtractedReservation) -> list[tuple[datetime, ZoneInfo | None]]:
    """When the traveller is somewhere, with that place's zone, for one booking."""
    return [(moment, _zone(moment, place)) for moment, place in places(r)]


def _amount(delta: timedelta) -> str:
    minutes = abs(int(delta.total_seconds())) // 60
    hours, rest = divmod(minutes, 60)
    if hours and rest:
        return f"{hours} h {rest:02d}"
    return f"{hours} h" if hours else tr("{rest} min").format(rest=rest)


def _zone_change(r: ExtractedReservation) -> ClockChange | None:
    if r.type not in _JOURNEYS:
        return None
    moments = _moments(r)
    if len(moments) != 2:
        return None
    (left, left_zone), (arrived, arrival_zone) = moments
    before, after = left.utcoffset(), arrived.utcoffset()
    if before is None or after is None or before == after:
        return None
    if left_zone is not None and arrival_zone is not None and left_zone.key == arrival_zone.key:
        return None  # one zone: a DST change during the journey, not another zone
    _, _, end_place, _ = _JOURNEYS[r.type]
    town = _town(_m(_m(r.raw.get("reservationFor")).get(end_place)))
    amount = _amount(after - before)
    if town is None:
        text = (
            tr("Local time: {amount} ahead")
            if after > before
            else tr("Local time: {amount} behind")
        )
        return ClockChange(arrived, "zone", text.format(amount=amount))
    text = (
        tr("{town} time: {amount} ahead") if after > before else tr("{town} time: {amount} behind")
    )
    return ClockChange(arrived, "zone", text.format(town=town, amount=amount))


def _transition(zone: ZoneInfo, start: datetime, end: datetime) -> datetime | None:
    """The first minute in (start, end] where ``zone``'s offset changes. The search runs
    in UTC: arithmetic between two times of one zone is wall-clock time in Python."""
    low = start.astimezone(UTC).replace(second=0, microsecond=0)
    high = end.astimezone(UTC)
    if low.astimezone(zone).utcoffset() == high.astimezone(zone).utcoffset():
        return None
    while high - low > timedelta(minutes=1):
        middle = (low + (high - low) / 2).replace(second=0, microsecond=0)
        if middle.astimezone(zone).utcoffset() == low.astimezone(zone).utcoffset():
            low = middle
        else:
            high = middle
    return high.replace(second=0, microsecond=0).astimezone(zone)


def _dst_text(zone: ZoneInfo, at: datetime) -> str:
    before = (at - timedelta(minutes=1)).astimezone(zone).utcoffset()
    after = at.astimezone(zone).utcoffset()
    assert before is not None and after is not None
    # the local time the clocks show when they change: 03:00 in autumn, 02:00 in spring
    just_before = (at.astimezone(UTC) - timedelta(minutes=1)).astimezone(zone)
    when = just_before.replace(tzinfo=None) + timedelta(minutes=1)
    day = f"{i18n.day(when)}, {when:%H:%M}"
    text = (
        tr("Clocks go forward {amount} · {day}")
        if after > before
        else tr("Clocks go back {amount} · {day}")
    )
    return text.format(amount=_amount(after - before), day=day)


def clock_changes(reservations: Sequence[ExtractedReservation]) -> list[ClockChange]:
    """The clock changes of a trip, in time order."""
    found: list[ClockChange] = [c for r in reservations if (c := _zone_change(r))]
    moments = sorted((m for r in reservations for m in _moments(r)), key=lambda m: m[0])
    here: ZoneInfo | None = None
    seen: set[datetime] = set()
    for (moment, zone), (following, next_zone) in itertools.pairwise(moments):
        here = zone or here
        if here is None or (next_zone is not None and next_zone.key != here.key):
            continue
        at = _transition(here, moment, following)
        if at is not None and at not in seen:
            seen.add(at)
            found.append(ClockChange(at, "dst", _dst_text(here, at)))
    return sorted(found, key=lambda c: c.at)
