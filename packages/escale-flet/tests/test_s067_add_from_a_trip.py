"""S067 — "Add a booking…" from a trip starts the editor on that trip's dates, and says
where a booking outside the trip went."""

from __future__ import annotations

import asyncio
import time
from collections.abc import Iterator
from datetime import datetime
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core.extraction import Document
from escale_core.importer import reservation_from_jsonld
from escale_core.store import InMemoryReservationStore
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, button, click, tagged, texts

scenarios("S067.feature")


@pytest.fixture(autouse=True)
def paris(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("TZ", "Europe/Paris")
    time.tzset()
    yield
    monkeypatch.undo()
    time.tzset()


LYON: dict[str, Any] = {
    "@type": "LodgingReservation",
    "reservationNumber": "H1",
    "checkinTime": "2027-07-03T15:00:00+02:00",
    "checkoutTime": "2027-07-09T11:00:00+02:00",
    "reservationFor": {
        "@type": "LodgingBusiness",
        "name": "Hôtel",
        "address": {"@type": "PostalAddress", "addressLocality": "Lyon"},
    },
}


class World:
    def __init__(self) -> None:
        self.page = FakePage(width=1000)
        self.store = InMemoryReservationStore()
        self.now = datetime.fromisoformat("2027-06-20T09:00:00+02:00")
        found = reservation_from_jsonld(LYON, ("d",))
        assert found is not None
        asyncio.run(self.store.add(Document("d", "t.pdf", "application/pdf"), [found]))

    def open(self) -> None:
        self.shell = Shell(store=self.store, clock=lambda: self.now)
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())

    def add(self, kind: str) -> None:
        [menu] = [c for c in self.shell.add_button.controls if isinstance(c, ft.PopupMenuButton)]
        [item] = [i for i in menu.items if cast(ft.Text, i.content).value == "Add a booking…"]
        click(item)
        click(tagged(self.page.dialog, "manual_kind", kind))

    def field(self, name: str) -> Any:
        return tagged(self.page.dialog, "field", name)


@pytest.fixture
def world() -> World:
    return World()


@given('the trip "Lyon" from 3 to 9 July')
def lyon(world: World) -> None:
    world.open()
    assert world.shell.trip is not None and world.shell.trip.name == "Lyon"


@when("the user adds a train from that trip")
def add_train(world: World) -> None:
    world.add("train")


@when("the user adds from it a train on 20 July")
def add_train_later(world: World) -> None:
    world.add("train")
    for name, value in (
        ("departure_name", "Lyon Part-Dieu"),
        ("departure_date", "2027-07-20"),
        ("departure_time", "08:00"),
        ("arrival_name", "Paris Gare de Lyon"),
        ("arrival_date", "2027-07-20"),
        ("arrival_time", "10:00"),
    ):
        world.field(name).value = value
        world.field(name).on_change(None)
    click(button(world.page.dialog, "Save"))


@then("the train editor's date is 3 July")
def train_on_3_july(world: World) -> None:
    assert world.field("departure_date").value == "2027-07-03"


@then("the app says the train is in another trip")
def says_other_trip(world: World) -> None:
    assert any("another trip" in t for t in texts(world.page.dialog)), texts(world.page.dialog)


# --- details ---


def test_today_when_today_is_inside_the_trip(world: World) -> None:
    world.now = datetime.fromisoformat("2027-07-05T09:00:00+02:00")
    lyon(world)
    world.add("event")
    assert world.field("start_date").value == "2027-07-05"


def test_a_stay_starts_on_its_check_in(world: World) -> None:
    lyon(world)
    world.add("stay")
    assert world.field("check_in_date").value == "2027-07-03"


def test_without_a_trip_nothing_is_filled() -> None:
    world = World()
    world.store = InMemoryReservationStore()
    world.open()
    world.add("train")
    assert world.field("departure_date").value == ""
