"""S042b — a picked connection goes in the trip; the old booking is kept, replaced.

The old booking becomes ``ReservationCancelled`` (KDE Itinerary reads it) and
``escaleReplaced`` (only Escale reads it); each train or bus of the journey becomes a
planned booking (``ReservationPending``) in the old one's trip.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable
from datetime import datetime, timedelta
from typing import Any

from escale_core.connections import Journey, Ride, Stop
from escale_core.importer import reservation_from_jsonld
from escale_core.outings import PENDING
from escale_core.replacement import REPLACED, planned, replace_with, replaced
from escale_core.stays import cancelled
from escale_core.store import InMemoryReservationStore, identity
from escale_core.trips import group

BOOKED = datetime.fromisoformat("2026-12-09T08:00:00+01:00")
CANCELLED = "http://schema.org/ReservationCancelled"
LYON = {
    "@type": "TrainStation",
    "name": "Lyon Part-Dieu",
    "geo": {"@type": "GeoCoordinates", "latitude": 45.7606, "longitude": 4.8593},
}


def run[T](coro: Awaitable[T]) -> T:
    return asyncio.run(coro)  # type: ignore[arg-type]


def train() -> Any:
    r = reservation_from_jsonld(
        {
            "@type": "TrainReservation",
            "reservationNumber": "ABC123",
            "underName": {"@type": "Person", "name": "Jane Doe"},
            "reservedTicket": {"@type": "Ticket", "ticketToken": "qrCode:DEMO"},
            "reservationFor": {
                "@type": "TrainTrip",
                "trainNumber": "TGV 6607",
                "departureStation": {"@type": "TrainStation", "name": "Paris Gare de Lyon"},
                "departureTime": BOOKED.isoformat(),
                "arrivalStation": LYON,
                "arrivalTime": (BOOKED + timedelta(hours=2)).isoformat(),
            },
        },
        ("ticket",),
    )
    assert r is not None
    return r


def hotel() -> Any:
    r = reservation_from_jsonld(
        {
            "@type": "LodgingReservation",
            "reservationNumber": "H1",
            "reservationFor": {"@type": "LodgingBusiness", "name": "Hôtel de Lyon"},
            "checkinTime": (BOOKED + timedelta(hours=4)).isoformat(),
            "checkoutTime": (BOOKED + timedelta(days=1)).isoformat(),
        },
        (),
    )
    assert r is not None
    return r


def ride(mode: Any, name: str, origin: str, leaves: str, destination: str, arrives: str) -> Ride:
    return Ride(
        mode,
        name,
        Stop(origin, datetime.fromisoformat(leaves)),
        Stop(destination, datetime.fromisoformat(arrives)),
    )


DIRECT = Journey(
    (
        ride(
            "train",
            "TGV INOUI 6611",
            "Paris Gare de Lyon",
            "2026-12-09T08:30:00Z",
            "Lyon Part-Dieu",
            "2026-12-09T10:31:00Z",
        ),
    )
)
VIA_DIJON = Journey(
    (
        ride(
            "train",
            "TER 891000",
            "Paris Gare de Lyon",
            "2026-12-09T08:10:00Z",
            "Dijon Ville",
            "2026-12-09T09:50:00Z",
        ),
        ride(
            "other",
            "Tram T1",
            "Dijon Ville",
            "2026-12-09T09:55Z",
            "Dijon Gare",
            "2026-12-09T10:00Z",
        ),
        ride(
            "bus",
            "Car 44",
            "Dijon Gare",
            "2026-12-09T10:10:00Z",
            "Lyon Part-Dieu",
            "2026-12-09T12:40:00Z",
        ),
    )
)


def test_each_train_or_bus_becomes_a_planned_booking() -> None:
    old = train()
    [first, second] = planned(VIA_DIJON, old)  # the tram is no booking
    assert (first.type, second.type) == ("TrainReservation", "BusReservation")
    assert first.raw["reservationStatus"] == PENDING
    assert first.raw["reservationFor"]["trainNumber"] == "TER 891000"
    assert second.raw["reservationFor"]["busNumber"] == "Car 44"
    assert second.raw["reservationFor"]["departureBusStop"]["name"] == "Dijon Gare"
    assert "reservedTicket" not in first.raw and first.reference is None
    assert first.raw["underName"] == {"@type": "Person", "name": "Jane Doe"}


def test_times_read_in_the_booked_stations_zones_and_the_ends_keep_their_places() -> None:
    [new] = planned(DIRECT, train())
    assert new.departure is not None and new.arrival is not None
    assert new.departure.time == datetime.fromisoformat("2026-12-09T09:30:00+01:00")
    assert new.departure.time.utcoffset() == timedelta(hours=1)
    assert new.raw["reservationFor"]["arrivalStation"] == LYON  # with its coordinates
    assert new.raw["reservationFor"]["departureStation"]["name"] == "Paris Gare de Lyon"


def test_the_old_booking_is_kept_cancelled_and_replaced_the_new_one_in_its_trip() -> None:
    store = InMemoryReservationStore()
    old, stay = train(), hotel()
    run(store.add(None, [old, stay]))
    [trip] = group(run(store.reservations()))
    added = run(replace_with(store, trip, old, DIRECT))

    kept = run(store.reservations())
    [was] = [r for r in kept if r.reference == "ABC123"]
    assert cancelled(was) and replaced(was) and was.raw[REPLACED] is True
    assert was.raw["reservationStatus"] == CANCELLED
    assert was.raw["reservedTicket"]["ticketToken"] == "qrCode:DEMO"  # for a refund
    assert identity(was) == identity(old)  # the same calendar event
    assert [identity(r) for r in added] == [
        identity(r) for r in kept if r.raw.get("reservationStatus") == PENDING
    ]
    [one] = group(kept)  # one trip still
    ids = run(store.trip_ids())
    assert len({ids.get(identity(r)) for r in one.reservations}) == 1


def test_the_new_booking_takes_the_trip_and_its_name() -> None:
    store = InMemoryReservationStore()
    old, stay = train(), hotel()
    run(store.add(None, [old, stay]))
    [trip] = group(run(store.reservations()))
    run(store.pin_trip(trip.reservations, "t-1"))
    run(store.name_trip(trip.reservations, "Lyon"))
    [new] = run(replace_with(store, trip, old, DIRECT))
    assert run(store.trip_ids())[identity(new)] == "t-1"
    assert run(store.trip_names())[identity(new)] == "Lyon"


def test_only_a_replaced_booking_is_replaced() -> None:
    assert not replaced(train())
