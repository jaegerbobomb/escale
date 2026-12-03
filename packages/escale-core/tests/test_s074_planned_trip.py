"""S074 — a trip created by hand: a planned event over its days, that bookings join."""

from __future__ import annotations

import asyncio
from datetime import date, datetime
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from pytest_bdd import given, scenario, then, when

from escale_core.importer import reservation_from_jsonld
from escale_core.outings import create_trip, is_planned, new_trip
from escale_core.store import InMemoryReservationStore
from escale_core.trips import browse, group

LONDON = ZoneInfo("Europe/London")


@scenario("S074.feature", "New trip")
def test_new_trip() -> None:
    pass


@scenario("S074.feature", "A booking joins the new trip")
def test_a_booking_joins_the_new_trip() -> None:
    pass


def trips_of(store: InMemoryReservationStore) -> Any:
    return group(
        asyncio.run(store.reservations()),
        asyncio.run(store.trip_names()),
        asyncio.run(store.trip_ids()),
    )


@pytest.fixture
def world() -> dict[str, Any]:
    return {"store": InMemoryReservationStore()}


@given("no trip between 7 and 12 December")
def nothing(world: dict[str, Any]) -> None:
    assert trips_of(world["store"]) == []


@when('the user creates the trip "Scotland" from 7 to 12 December')
def create(world: dict[str, Any]) -> None:
    asyncio.run(
        create_trip(world["store"], "Scotland", date(2026, 12, 7), date(2026, 12, 12), LONDON)
    )


@then('My trips shows the trip "Scotland" from 7 to 12 December')
def listed(world: dict[str, Any]) -> None:
    now = datetime(2026, 12, 3, 9, 0, tzinfo=LONDON)
    [(title, [trip])] = browse(trips_of(world["store"]), now, kind="trip")
    assert title == "Upcoming"
    assert (trip.kind, trip.name) == ("trip", "Scotland")
    assert (trip.start.date(), trip.end.date()) == (date(2026, 12, 7), date(2026, 12, 12))
    [plan] = trip.reservations
    assert is_planned(plan)


@given('the planned trip "Scotland" from 7 to 12 December')
def scotland(world: dict[str, Any]) -> None:
    create(world)


@when("a stay in Edinburgh from 8 to 10 December is added")
def stay(world: dict[str, Any]) -> None:
    r = reservation_from_jsonld(
        {
            "@type": "LodgingReservation",
            "checkinTime": "2026-12-08T15:00:00+00:00",
            "checkoutTime": "2026-12-10T11:00:00+00:00",
            "reservationFor": {
                "@type": "LodgingBusiness",
                "name": "Old Town Rooms",
                "address": {"@type": "PostalAddress", "addressLocality": "Edinburgh"},
            },
        },
        (),
    )
    assert r is not None
    asyncio.run(world["store"].add(None, [r]))


@then('the stay is in the trip "Scotland"')
def joined(world: dict[str, Any]) -> None:
    [trip] = trips_of(world["store"])
    assert (trip.name, trip.kind, len(trip.reservations)) == ("Scotland", "trip", 2)


# --- details ---


def test_a_planned_trip_covers_its_days_in_local_time() -> None:
    plan = new_trip("Scotland", date(2026, 12, 7), date(2026, 12, 12), LONDON)
    target = plan.raw["reservationFor"]
    assert target["name"] == "Scotland"
    assert target["startDate"] == "2026-12-07T00:00:00+00:00"
    assert target["endDate"] == "2026-12-12T23:59:00+00:00"
    assert is_planned(plan)


def test_a_one_day_trip_is_still_a_trip_of_its_dates() -> None:
    plan = new_trip("Day out", date(2026, 12, 7), date(2026, 12, 7), LONDON)
    assert plan.raw["reservationFor"]["endDate"] == "2026-12-07T23:59:00+00:00"


def test_the_last_day_must_not_come_before_the_first() -> None:
    with pytest.raises(ValueError):
        new_trip("Scotland", date(2026, 12, 12), date(2026, 12, 7), LONDON)


def test_the_name_must_not_be_empty() -> None:
    with pytest.raises(ValueError):
        new_trip(" ", date(2026, 12, 7), date(2026, 12, 12), LONDON)


def test_a_planned_trip_shows_only_while_nothing_else_is_in_it() -> None:
    from escale_core.outings import bookings, is_planned_trip

    store = InMemoryReservationStore()
    scotland(store_world := {"store": store})
    [alone] = trips_of(store)
    assert bookings(alone.reservations) == alone.reservations  # nothing else: shown
    stay(store_world)
    [trip] = trips_of(store)
    [shown] = bookings(trip.reservations)
    assert shown.type == "LodgingReservation"
    assert is_planned_trip(next(r for r in trip.reservations if r is not shown))


def test_a_planned_outing_is_not_a_planned_trip() -> None:
    from escale_core.outings import is_planned_trip, new_outing

    assert not is_planned_trip(new_outing("Birthday", date(2026, 12, 7), LONDON))
    assert is_planned_trip(new_trip("Scotland", date(2026, 12, 7), date(2026, 12, 12), LONDON))
