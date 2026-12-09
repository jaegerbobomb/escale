"""Put a picked connection in the trip, in place of the old booking (S042b).

The old booking is kept, with its ticket and reference (a refund or a compensation
claim may need them): ``reservationStatus: ReservationCancelled``, which KDE Itinerary
reads, and ``escaleReplaced``, which only Escale reads, to show it as replaced rather
than as a disruption. Each train or bus of the journey becomes a planned booking
(``ReservationPending``, no ticket) in the old one's trip.
"""

from __future__ import annotations

import copy
import uuid
from collections.abc import Mapping
from datetime import datetime, tzinfo
from typing import Any

from escale_core.connections import Journey, Ride
from escale_core.extraction import ExtractedReservation
from escale_core.importer import parse_datetime, reservation_from_jsonld
from escale_core.outings import PENDING
from escale_core.store import ReservationStore, identity
from escale_core.trips import Trip

REPLACED = "escaleReplaced"
"""Escale's own field: the booking was replaced by another connection."""
CANCELLED = "http://schema.org/ReservationCancelled"
_KINDS: dict[str, tuple[str, str, str, str, str, str]] = {
    # ride mode -> reservation, trip, number field, place type, its two ends
    "train": (
        "TrainReservation",
        "TrainTrip",
        "trainNumber",
        "TrainStation",
        "departureStation",
        "arrivalStation",
    ),
    "bus": (
        "BusReservation",
        "BusTrip",
        "busNumber",
        "BusStation",
        "departureBusStop",
        "arrivalBusStop",
    ),
}


def replaced(r: ExtractedReservation) -> bool:
    return r.raw.get(REPLACED) is True


def _m(value: object) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _zone(trip: Mapping[str, Any], key: str) -> tzinfo | None:
    value = trip.get(key)
    moment = parse_datetime(value) if isinstance(value, str) else None
    return moment.tzinfo if moment is not None else None


def _booked_ends(old: ExtractedReservation) -> tuple[Mapping[str, Any], Mapping[str, Any]]:
    trip = _m(old.raw.get("reservationFor"))
    kind = next((k for k in _KINDS.values() if k[0] == old.type), None)
    if kind is None:
        return {}, {}
    return _m(trip.get(kind[4])), _m(trip.get(kind[5]))


def _place(kind: str, name: str, booked: Mapping[str, Any]) -> dict[str, Any]:
    """The booked station itself (its address and coordinates) when it is this one."""
    if booked.get("name") == name:
        return copy.deepcopy(dict(booked))
    return {"@type": kind, "name": name}


def _when(moment: datetime, zone: tzinfo | None) -> str:
    return moment.astimezone(zone).isoformat()


def _booking(
    ride: Ride,
    old: ExtractedReservation,
    zones: tuple[tzinfo | None, tzinfo | None],
    last: bool,
) -> ExtractedReservation | None:
    if ride.mode not in _KINDS:
        return None  # a walk, a tram, a metro: not a booking
    reservation, trip_type, number, place, leaves_key, arrives_key = _KINDS[ride.mode]
    origin, destination = _booked_ends(old)
    raw: dict[str, Any] = {
        "@type": reservation,
        "reservationStatus": PENDING,
        "reservationFor": {
            "@type": trip_type,
            number: ride.name,
            leaves_key: _place(place, ride.origin.name, origin),
            "departureTime": _when(ride.origin.at, zones[0]),
            arrives_key: _place(place, ride.destination.name, destination),
            # a change on the way is read in the departure's zone: right within a
            # country, approximately across a border
            "arrivalTime": _when(ride.destination.at, zones[1] if last else zones[0]),
        },
    }
    if "underName" in old.raw:
        raw["underName"] = copy.deepcopy(old.raw["underName"])
    return reservation_from_jsonld(raw, ())


def planned(journey: Journey, old: ExtractedReservation) -> list[ExtractedReservation]:
    """The planned bookings of ``journey``, for ``old``'s travellers; times in the
    booked stations' time zones."""
    trip = _m(old.raw.get("reservationFor"))
    zones = (
        _zone(trip, "departureTime"),
        _zone(trip, "arrivalTime") or _zone(trip, "departureTime"),
    )
    rides = journey.rides
    made = [_booking(r, old, zones, i == len(rides) - 1) for i, r in enumerate(rides)]
    return [b for b in made if b is not None]


def marked_replaced(old: ExtractedReservation) -> ExtractedReservation:
    raw = dict(copy.deepcopy(old.raw))
    raw["reservationStatus"] = CANCELLED
    raw[REPLACED] = True
    new = reservation_from_jsonld(raw, old.subject_of)
    assert new is not None  # the same type as ``old``
    return new


async def replace_with(
    store: ReservationStore, trip: Trip, old: ExtractedReservation, journey: Journey
) -> list[ExtractedReservation]:
    """Put ``journey`` in ``trip`` in place of ``old``; the planned bookings added."""
    added = planned(journey, old)
    await store.replace(old, marked_replaced(old))
    await store.add(None, added)
    ids, names = await store.trip_ids(), await store.trip_names()
    pinned = ids.get(identity(old))
    if pinned is None:  # keep the grouping from pulling them apart
        pinned = str(uuid.uuid4())
        await store.pin_trip([*trip.reservations, *added], pinned)
    else:
        await store.pin_trip(added, pinned)
    given = next((names[k] for r in trip.reservations if (k := identity(r)) in names), "")
    if given:
        await store.name_trip(added, given)
    return added
