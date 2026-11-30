"""S033 — an outing created by hand: a planned, all-day event that bookings join."""

from __future__ import annotations

import asyncio
from datetime import date
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core.importer import reservation_from_jsonld
from escale_core.outings import create_outing, is_planned, new_outing
from escale_core.store import InMemoryReservationStore
from escale_core.trips import browse, group

scenarios("S033.feature")

PARIS = ZoneInfo("Europe/Paris")


def trips_of(store: InMemoryReservationStore) -> Any:
    return group(
        asyncio.run(store.reservations()),
        asyncio.run(store.trip_names()),
        asyncio.run(store.trip_ids()),
    )


@pytest.fixture
def world() -> dict[str, Any]:
    return {"store": InMemoryReservationStore()}


@given("no outing on 12 March")
def nothing(world: dict[str, Any]) -> None:
    assert trips_of(world["store"]) == []


@when('the user creates "Birthday" on 12 March')
def create(world: dict[str, Any]) -> None:
    asyncio.run(create_outing(world["store"], "Birthday", date(2027, 3, 12), PARIS))


@then('"My trips" lists an empty outing "Birthday" on 12 March')
def listed(world: dict[str, Any]) -> None:
    [(title, [outing])] = browse(trips_of(world["store"]), _now(), kind="outing")
    assert title == "Upcoming"
    assert (outing.kind, outing.name, outing.start.date()) == (
        "outing",
        "Birthday",
        date(2027, 3, 12),
    )
    [plan] = outing.reservations
    assert is_planned(plan)


@given('the outing "Birthday" on 12 March')
def birthday(world: dict[str, Any]) -> None:
    create(world)


@when("a dinner at 20:00 on 12 March is added")
def dinner(world: dict[str, Any]) -> None:
    r = reservation_from_jsonld(
        {
            "@type": "FoodEstablishmentReservation",
            "startTime": "2027-03-12T20:00:00+01:00",
            "reservationFor": {
                "@type": "FoodEstablishment",
                "name": "Le Grand Café",
                "address": {"@type": "PostalAddress", "addressLocality": "Paris"},
            },
        },
        (),
    )
    assert r is not None
    asyncio.run(world["store"].add(None, [r]))


@then('the dinner is in the outing "Birthday"')
def joined(world: dict[str, Any]) -> None:
    [outing] = trips_of(world["store"])
    assert outing.name == "Birthday" and outing.kind == "outing"
    assert len(outing.reservations) == 2


def _now() -> Any:
    from datetime import datetime

    return datetime(2027, 3, 1, 9, 0, tzinfo=PARIS)


# --- details ---


def test_a_planned_outing_covers_the_day_in_local_time() -> None:
    plan = new_outing("Birthday", date(2026, 10, 25), PARIS)  # 25 h long: summer time ends
    target = plan.raw["reservationFor"]
    assert target["name"] == "Birthday"
    assert target["startDate"] == "2026-10-25T00:00:00+02:00"
    assert target["endDate"] == "2026-10-25T23:59:00+01:00"
    assert plan.raw["reservationStatus"] == "http://schema.org/ReservationPending"
    assert is_planned(plan)


def test_a_bought_ticket_is_not_planned() -> None:
    ticket = reservation_from_jsonld(
        {
            "@type": "EventReservation",
            "reservationFor": {"@type": "Event", "name": "Concert", "startDate": "2027-03-12"},
        },
        (),
    )
    assert ticket is not None and not is_planned(ticket)


def test_the_name_must_not_be_empty() -> None:
    with pytest.raises(ValueError):
        new_outing("  ", date(2027, 3, 12), PARIS)
