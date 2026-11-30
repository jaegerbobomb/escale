"""S036c — a booking moved to another trip, with S036b's trip ids."""

from __future__ import annotations

import asyncio
from typing import Any

import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core.extraction import ExtractedReservation
from escale_core.importer import reservation_from_jsonld
from escale_core.store import InMemoryReservationStore, ReservationStore, identity
from escale_core.trip_changes import move_booking
from escale_core.trips import Trip, group

scenarios("S036c.feature")


def stay(ref: str, town: str, start: str, end: str) -> ExtractedReservation:
    r = reservation_from_jsonld(
        {
            "@type": "LodgingReservation",
            "reservationNumber": ref,
            "reservationFor": {
                "@type": "LodgingBusiness",
                "name": f"Hotel {ref}",
                "address": {"@type": "PostalAddress", "addressLocality": town},
            },
            "checkinTime": f"2027-07-{start}T15:00:00+02:00",
            "checkoutTime": f"2027-07-{end}T11:00:00+02:00",
        },
        (),
    )
    assert r is not None
    return r


def concert(ref: str, day: str) -> ExtractedReservation:
    r = reservation_from_jsonld(
        {
            "@type": "EventReservation",
            "reservationNumber": ref,
            "reservationFor": {
                "@type": "Event",
                "name": "Concert",
                "startDate": f"2027-07-{day}T20:00:00+02:00",
                "location": {
                    "@type": "Place",
                    "name": "Halle",
                    "address": {"@type": "PostalAddress", "addressLocality": "Lyon"},
                },
            },
        },
        (),
    )
    assert r is not None
    return r


HOTEL, CONCERT = stay("H1", "Lyon", "03", "05"), concert("C1", "04")
ANNECY = stay("A1", "Annecy", "12", "14")


async def trips_of(store: ReservationStore) -> list[Trip]:
    return group(await store.reservations(), await store.trip_names(), await store.trip_ids())


def refs(store: ReservationStore) -> list[list[str]]:
    return [[r.reference or "" for r in t.reservations] for t in asyncio.run(trips_of(store))]


@pytest.fixture
def world() -> dict[str, Any]:
    return {"store": InMemoryReservationStore()}


@given("a trip to Lyon with a hotel and a concert, and a trip to Annecy")
def lyon_and_annecy(world: dict[str, Any]) -> None:
    store = world["store"]
    asyncio.run(store.add(None, [HOTEL, CONCERT, ANNECY]))
    assert refs(store) == [["H1", "C1"], ["A1"]]


@when("the user moves the concert to the trip to Annecy")
def move(world: dict[str, Any]) -> None:
    store = world["store"]
    lyon, annecy = asyncio.run(trips_of(store))
    asyncio.run(move_booking(store, CONCERT, lyon, annecy))


@then("the trip to Lyon has the hotel, and the trip to Annecy has the concert")
def moved(world: dict[str, Any]) -> None:
    assert refs(world["store"]) == [["H1"], ["C1", "A1"]]


# --- details ---


def test_the_booking_takes_the_target_s_name() -> None:
    store = InMemoryReservationStore()
    asyncio.run(store.add(None, [HOTEL, CONCERT, ANNECY]))
    lyon, annecy = asyncio.run(trips_of(store))
    asyncio.run(store.name_trip(lyon.reservations, "Weekend"))
    asyncio.run(store.name_trip(annecy.reservations, "Alps"))
    lyon, annecy = asyncio.run(trips_of(store))
    asyncio.run(move_booking(store, CONCERT, lyon, annecy))
    assert refs(store) == [["H1"], ["C1", "A1"]]
    assert [t.name for t in asyncio.run(trips_of(store))] == ["Weekend", "Alps"]


def test_a_booking_moves_into_a_merged_trip_under_its_id() -> None:
    store = InMemoryReservationStore()
    asyncio.run(store.add(None, [HOTEL, CONCERT, ANNECY]))
    asyncio.run(store.pin_trip([ANNECY], "t-annecy"))
    lyon, annecy = asyncio.run(trips_of(store))
    asyncio.run(move_booking(store, CONCERT, lyon, annecy))
    assert asyncio.run(store.trip_ids())[identity(CONCERT)] == "t-annecy"


def test_the_last_booking_of_a_trip_moves_and_the_trip_is_gone() -> None:
    store = InMemoryReservationStore()
    asyncio.run(store.add(None, [HOTEL, ANNECY]))
    lyon, annecy = asyncio.run(trips_of(store))
    asyncio.run(move_booking(store, HOTEL, lyon, annecy))
    assert refs(store) == [["H1", "A1"]]
