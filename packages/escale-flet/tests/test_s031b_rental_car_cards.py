"""S031b — Rental car pick-up and drop-off cards."""

from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenarios, then

from escale_core.extraction import Document
from escale_core.importer import reservation_from_jsonld
from escale_core.store import InMemoryReservationStore
from escale_core.trips import group, span
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, texts, walk

scenarios("S031b.feature")

CAR: dict[str, Any] = {
    "@type": "RentalCarReservation",
    "reservationNumber": "RC1",
    "pickupTime": "2027-07-03T10:00:00+02:00",
    "dropoffTime": "2027-07-09T18:00:00+02:00",
    "pickupLocation": {
        "@type": "Place",
        "name": "Nice Airport T2",
        "address": {"@type": "PostalAddress", "addressLocality": "Nice"},
    },
    "dropoffLocation": {"@type": "Place", "name": "Marseille Saint-Charles"},
    "reservationFor": {
        "@type": "RentalCar",
        "name": "Fiat 500",
        "rentalCompany": {"@type": "Organization", "name": "Rent-a-Car"},
    },
}


class World:
    def __init__(self) -> None:
        self.page = FakePage(width=1000)
        self.store = InMemoryReservationStore()
        self.now = datetime.fromisoformat("2027-07-01T09:00:00+02:00")

    def show(self) -> Shell:
        r = reservation_from_jsonld(CAR, ("d",))
        assert r is not None
        asyncio.run(self.store.add(Document("d", "c.pdf", "application/pdf"), [r]))
        self.shell = Shell(store=self.store, clock=lambda: self.now)
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())
        return self.shell

    def cards(self) -> list[Any]:
        return [
            c for c in walk(self.shell.body) if isinstance(c.data, dict) and "segment" in c.data
        ]


@pytest.fixture
def world() -> World:
    return World()


@given("a rental car picked up on 3 July and dropped off on 9 July")
def rental(world: World) -> None:
    world.show()


@then("the timeline shows a pick-up card on 3 July and a drop-off card on 9 July")
def two_cards(world: World) -> None:
    pickup, dropoff = world.cards()
    assert "Rental Car Pick-up" in texts(pickup)
    assert any("Sat 3 Jul" in t and "10:00" in t for t in texts(pickup)), texts(pickup)
    assert any("Nice Airport T2" in t for t in texts(pickup))
    assert "Rental Car Drop-off" in texts(dropoff)
    assert any("Fri 9 Jul" in t and "18:00" in t for t in texts(dropoff)), texts(dropoff)
    assert any("Marseille Saint-Charles" in t for t in texts(dropoff))
    assert pickup.data["segment"] != dropoff.data["segment"]


# --- details ---


def test_a_rental_car_spans_its_trip() -> None:
    r = reservation_from_jsonld(CAR, ())
    assert r is not None
    assert span(r) == (
        datetime.fromisoformat(CAR["pickupTime"]),
        datetime.fromisoformat(CAR["dropoffTime"]),
    )
    [trip] = group([r])
    assert trip.end == datetime.fromisoformat(CAR["dropoffTime"])


def test_only_the_pick_up_is_next(world: World) -> None:
    world.show()
    pickup, dropoff = world.cards()
    assert pickup.data["next"] and not dropoff.data["next"]


def test_once_picked_up_the_drop_off_is_next(world: World) -> None:
    world.now = datetime.fromisoformat("2027-07-05T09:00:00+02:00")
    world.show()
    pickup, dropoff = world.cards()
    assert pickup.data["density"] == "compact"
    assert dropoff.data["next"]


def test_both_cards_open_the_rental_s_detail(world: World) -> None:
    world.show()
    _, dropoff = world.cards()
    dropoff.on_click(None)
    shown = texts(world.shell.body)
    assert world.shell.detail is not None and world.shell.detail.reference == "RC1"
    for label in ("Pick-up", "Drop-off", "Vehicle", "Company"):
        assert label in shown
    assert "Fiat 500" in shown and "Rent-a-Car" in shown
