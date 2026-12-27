"""Group reservations into trips and outings (S010a).

A simpler cousin of KDE Itinerary's ``TripGroupManager``: no home location yet, so a trip
closes when the traveller is back where it started, or when nothing follows soon enough:
a booking in the town the traveller is in joins whatever the days in between, one in
another town within three days (S068), and none past 20 days, as in KDE Itinerary.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta
from typing import Any, Literal

from escale_core.extraction import ExtractedReservation
from escale_core.i18n import tr
from escale_core.importer import parse_datetime
from escale_core.store import identity

TripKind = Literal["trip", "outing"]

GAP = timedelta(days=1)
"""A reservation starting within this time of the trip's end joins it, always."""

OTHER_TOWN_GAP = timedelta(days=3)
"""Until back where it started, a reservation in another town joins within this time:
two free days between a check-out and the next booking (S068)."""

LONGEST_TRIP = timedelta(days=20)
"""No trip is longer: KDE Itinerary's ``MaximumTripDuration`` (S068)."""

OUTING_GAP = timedelta(hours=4)
"""Bookings with no stay and no journey are one outing while the next starts within this
time of the previous one's end, the same day and in the same town (S032)."""

_TRANSPORT = {"TrainReservation", "FlightReservation", "BusReservation", "BoatReservation"}


@dataclass(frozen=True)
class Trip:
    kind: TripKind
    name: str
    start: datetime
    end: datetime
    reservations: tuple[ExtractedReservation, ...]


@dataclass(frozen=True)
class _Timed:
    reservation: ExtractedReservation
    start: datetime
    end: datetime


def _mapping(value: object) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def span(reservation: ExtractedReservation) -> tuple[datetime, datetime] | None:
    """When a reservation starts and ends, from its JSON-LD; ``None`` without any time."""
    raw = reservation.raw
    target = _mapping(raw.get("reservationFor"))
    if reservation.departure is not None or reservation.arrival is not None:
        start = reservation.departure.time if reservation.departure else None
        end = reservation.arrival.time if reservation.arrival else None
    elif reservation.type == "LodgingReservation":
        start, end = parse_datetime(raw.get("checkinTime")), parse_datetime(raw.get("checkoutTime"))
    elif reservation.type == "RentalCarReservation":  # S031b
        start, end = parse_datetime(raw.get("pickupTime")), parse_datetime(raw.get("dropoffTime"))
    elif reservation.type == "EventReservation":
        start, end = parse_datetime(target.get("startDate")), parse_datetime(target.get("endDate"))
    else:
        start = parse_datetime(raw.get("startTime")) or parse_datetime(target.get("startDate"))
        end = parse_datetime(raw.get("endTime")) or parse_datetime(target.get("endDate"))
    start = start or end
    if start is None:
        known = day_only(reservation)
        if known is None:
            return None
        start = parse_datetime(f"{known.isoformat()}T23:59:59")  # KDE's sortutil (S080)
        if start is None:
            return None
    return start, max(end or start, start)


def day_only(reservation: ExtractedReservation) -> date | None:
    """The day of a flight or train known only by it (KItinerary's ``departureDay``, on
    ``Flight`` and ``TrainTrip``, S080): ``None`` when it has a time, or no day."""
    if reservation.departure is not None and reservation.departure.time is not None:
        return None
    target = _mapping(reservation.raw.get("reservationFor"))
    try:
        return date.fromisoformat(str(target.get("departureDay")))
    except ValueError:
        return None


def undated(reservations: Iterable[ExtractedReservation]) -> tuple[ExtractedReservation, ...]:
    """The bookings in no trip, having no date at all: listed apart, never hidden (S080)."""
    return tuple(r for r in reservations if span(r) is None)


def _town(place: object) -> str | None:
    place = _mapping(place)
    town = _mapping(place.get("address")).get("addressLocality")
    if isinstance(town, str) and town:
        return town
    name = place.get("name")
    return name if isinstance(name, str) and name else None


def _ends(reservation: ExtractedReservation) -> tuple[str | None, str | None]:
    """Town (or place name) a transport leaves from and arrives at."""
    if reservation.type not in _TRANSPORT:
        return None, None
    trip = _mapping(reservation.raw.get("reservationFor"))
    keys = {
        "TrainReservation": ("departureStation", "arrivalStation"),
        "FlightReservation": ("departureAirport", "arrivalAirport"),
        "BusReservation": ("departureBusStop", "arrivalBusStop"),
        "BoatReservation": ("departureBoatTerminal", "arrivalBoatTerminal"),
    }[reservation.type]
    return _town(trip.get(keys[0])), _town(trip.get(keys[1]))


def _place(reservation: ExtractedReservation) -> tuple[str | None, str | None]:
    """Town where a reservation begins and where it leaves the traveller."""
    if reservation.type in _TRANSPORT:
        return _ends(reservation)
    raw = reservation.raw
    target = _mapping(raw.get("reservationFor"))
    if reservation.type == "RentalCarReservation":
        return _town(raw.get("pickupLocation")), _town(raw.get("dropoffLocation"))
    if reservation.type == "EventReservation":
        town = _town(target.get("location"))
    else:  # a stay, a table: the place itself
        town = _town(target)
    return town, town


def _same(a: str | None, b: str | None) -> bool:
    return a is not None and b is not None and a.strip().casefold() == b.strip().casefold()


def _is_outing(items: Sequence[_Timed]) -> bool:
    days = {item.start.date() for item in items} | {item.end.date() for item in items}
    kinds = {item.reservation.type for item in items}
    return len(days) == 1 and not kinds & (_TRANSPORT | {"LodgingReservation"})


def _event_name(reservation: ExtractedReservation) -> str | None:
    name = _mapping(reservation.raw.get("reservationFor")).get("name")
    return name if isinstance(name, str) and name else None


def _name(kind: TripKind, items: Sequence[_Timed]) -> str:
    if kind == "outing":
        names = [n for n in (_event_name(i.reservation) for i in items) if n]
        return " + ".join(dict.fromkeys(names)) or tr("Outing")
    for item in items:
        if item.reservation.type == "LodgingReservation":
            town = _town(item.reservation.raw.get("reservationFor"))
            if town:
                return town
    for item in items:
        _, arrival = _ends(item.reservation)
        if arrival:
            return arrival
    return _event_name(items[0].reservation) or tr("Trip")


def _trip(items: Sequence[_Timed]) -> Trip:
    kind: TripKind = "outing" if _is_outing(items) else "trip"
    return Trip(
        kind=kind,
        name=_name(kind, items),
        start=items[0].start,
        end=max(item.end for item in items),
        reservations=tuple(item.reservation for item in items),
    )


def _auto(timed: Sequence[_Timed]) -> list[list[_Timed]]:
    """Escale's own grouping (S010a, S068), on reservations in time order."""
    groups: list[list[_Timed]] = []
    current: list[_Timed] = []
    origin: str | None = None
    here: str | None = None
    """The town the traveller is in, as of the trip's last booking."""
    back_home = False
    for item in timed:
        starts_in, leaves_in = _place(item.reservation)
        if current:
            gap = item.start - max(i.end for i in current)
            within = item.start - current[0].start <= LONGEST_TRIP
            waiting = origin is not None and not back_home
            joins = gap <= GAP or (
                within
                and not back_home
                and (waiting or _same(starts_in, here) or gap <= OTHER_TOWN_GAP)
            )
            if not joins:
                groups.append(current)
                current, origin, here, back_home = [], None, None, False
        if not current:
            origin, _ = _ends(item.reservation)
        current.append(item)
        here = leaves_in or here
        _, arrival = _ends(item.reservation)
        if origin is not None and arrival == origin and len(current) > 1:
            back_home = True
    if current:
        groups.append(current)
    return groups


def _local(items: Sequence[_Timed]) -> bool:
    """No journey and no stay: what an outing is made of."""
    kinds = {item.reservation.type for item in items}
    return not kinds & (_TRANSPORT | {"LodgingReservation"})


def _outings(items: Sequence[_Timed]) -> list[list[_Timed]]:
    """``items`` (local bookings, in time order) as outings: close in time, on one day,
    in one town (S032)."""
    found: list[list[_Timed]] = []
    for item in items:
        if found:
            last = found[-1]
            _, there = _place(last[-1].reservation)
            here, _ = _place(item.reservation)
            close = (
                item.start.date() == last[0].start.date()
                and item.start - max(i.end for i in last) <= OUTING_GAP
                and (there is None or here is None or _same(there, here))
            )
            if close:
                last.append(item)
                continue
        found.append([item])
    return found


def _pinned(groups: list[list[_Timed]], ids: Mapping[str, str]) -> list[list[_Timed]]:
    """The groups once the user's merges and splits are applied (S036b): bookings with
    the same trip id are one trip, whatever Escale would do; within one of Escale's
    groups, a booking without an id goes with the pinned booking before it (or the
    first one after it, if none comes before)."""
    found: dict[object, list[_Timed]] = {}
    for n, items in enumerate(groups):
        pins = [ids.get(identity(item.reservation)) for item in items]
        key: object = next((p for p in pins if p), ("auto", n))
        for item, pin in zip(items, pins, strict=True):
            key = pin or key
            found.setdefault(key, []).append(item)
    return sorted(
        (sorted(items, key=lambda i: (i.start, i.end)) for items in found.values()),
        key=lambda items: (items[0].start, items[0].end),
    )


def group(
    reservations: Iterable[ExtractedReservation],
    names: Mapping[str, str] | None = None,
    ids: Mapping[str, str] | None = None,
) -> list[Trip]:
    """Trips and outings, in time order; a booking with no date at all is left out, for
    ``undated`` to list (S080).
    ``names``: the names the user gave (booking identity -> name, S036a); a trip with
    one is called so instead of its town. ``ids``: the trips the user merged or split
    (booking identity -> trip id, S036b), which win over Escale's grouping."""
    timed = sorted(
        (_Timed(r, *s) for r in reservations if (s := span(r)) is not None),
        key=lambda item: (item.start, item.end),
    )
    groups = [part for g in _auto(timed) for part in (_outings(g) if _local(g) else [g])]
    trips = [_trip(items) for items in (_pinned(groups, ids) if ids else groups)]
    if not names:
        return trips
    named: list[Trip] = []
    for trip in trips:
        given = next((names[k] for r in trip.reservations if (k := identity(r)) in names), None)
        named.append(replace(trip, name=given) if given else trip)
    return named


@dataclass(frozen=True)
class Destination:
    """Where an imported booking would go (S004): the trip or outing it joins, by name,
    or ``None`` for a new one; ``kind``: that group's kind (#136)."""

    name: str | None
    kind: TripKind


def destinations(
    existing: Sequence[ExtractedReservation],
    new: Sequence[ExtractedReservation],
    names: Mapping[str, str] | None = None,
    ids: Mapping[str, str] | None = None,
) -> list[Destination]:
    """For each of ``new`` (an import to confirm, S004): the trip or outing it would join
    among ``existing``'s, or a new one, and of which kind."""
    known = {identity(r) for r in existing}
    trips = group([*existing, *(r for r in new if identity(r) not in known)], names, ids)
    found: list[Destination] = []
    for r in new:
        key = identity(r)
        trip = next((t for t in trips if key in {identity(x) for x in t.reservations}), None)
        if trip is None:
            found.append(Destination(None, "trip"))
            continue
        joins = any(identity(x) in known for x in trip.reservations)
        found.append(Destination(trip.name if joins else None, trip.kind))
    return found


def active_trip(trips: Sequence[Trip], now: datetime) -> Trip | None:
    """The trip in progress at ``now``, else the next one to start."""
    for trip in trips:
        if trip.start <= now <= trip.end:
            return trip
    upcoming = [trip for trip in trips if trip.start > now]
    return min(upcoming, key=lambda trip: trip.start) if upcoming else None


# --- "My trips" (S035) ---

TripFilter = Literal["all", "trip", "outing"]


def _texts(value: object) -> Iterable[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, Mapping):
        for item in value.values():
            yield from _texts(item)
    elif isinstance(value, list | tuple):
        for item in value:
            yield from _texts(item)


def matches(trip: Trip, query: str) -> bool:
    """Whether ``query`` is in the trip's name or in any text of its reservations:
    places, names, references (case ignored)."""
    wanted = query.strip().casefold()
    if not wanted:
        return True
    texts = [trip.name, *(t for r in trip.reservations for t in _texts(r.raw))]
    return any(wanted in t.casefold() for t in texts)


def browse(
    trips: Iterable[Trip], now: datetime, kind: TripFilter = "all", query: str = ""
) -> list[tuple[str, list[Trip]]]:
    """The "My trips" sections: "Upcoming" (in progress or to come, soonest first), then
    past trips by year, most recent first; empty sections are left out."""
    shown = [t for t in trips if (kind == "all" or t.kind == kind) and matches(t, query)]
    upcoming = sorted((t for t in shown if t.end >= now), key=lambda t: t.start)
    past = sorted((t for t in shown if t.end < now), key=lambda t: t.start, reverse=True)
    sections: list[tuple[str, list[Trip]]] = [(tr("Upcoming"), upcoming)] if upcoming else []
    for trip in past:
        year = str(trip.start.year)
        if not sections or sections[-1][0] != year:
            sections.append((year, []))
        sections[-1][1].append(trip)
    return sections
