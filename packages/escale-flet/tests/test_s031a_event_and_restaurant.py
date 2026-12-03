"""S031a — Event and restaurant editors."""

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
from escale_flet.demo import LONDON_TRIP_FULL
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, button, click, tagged, texts

scenarios("S031a.feature")

PARIS_STAY: dict[str, Any] = {
    "@type": "LodgingReservation",
    "reservationNumber": "H1",
    "checkinTime": "2027-07-08T15:00:00+02:00",
    "checkoutTime": "2027-07-10T11:00:00+02:00",
    "reservationFor": {
        "@type": "LodgingBusiness",
        "name": "Hôtel du Nord",
        "address": {"@type": "PostalAddress", "addressLocality": "Paris"},
    },
}


@pytest.fixture(autouse=True)
def paris(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("TZ", "Europe/Paris")
    time.tzset()
    yield
    monkeypatch.undo()
    time.tzset()


class World:
    def __init__(self) -> None:
        self.page = FakePage(width=1000)
        self.store = InMemoryReservationStore()
        self.now = datetime.fromisoformat("2027-07-08T09:00:00+02:00")

    def store_all(self, elements: list[dict[str, Any]]) -> None:
        found = [reservation_from_jsonld(e, ("d",)) for e in elements]
        asyncio.run(
            self.store.add(Document("d", "t.pdf", "application/pdf"), [r for r in found if r])
        )

    def open(self) -> None:
        self.shell = Shell(store=self.store, clock=lambda: self.now)
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())

    def add(self, kind: str) -> None:
        [menu] = [c for c in self.shell.add_button.controls if isinstance(c, ft.PopupMenuButton)]
        [item] = [i for i in menu.items if cast(ft.Text, i.content).value == "Add a booking…"]
        click(item)
        click(tagged(self.page.dialog, "manual_kind", kind))

    def fill(self, **values: str) -> None:
        for name, value in values.items():
            field = tagged(self.page.dialog, "field", name)
            field.value = value
            field.on_change(None)


@pytest.fixture
def world() -> World:
    return World()


@given("a trip to Paris")
def trip_to_paris(world: World) -> None:
    world.store_all([PARIS_STAY])


@given('the detail of the event "Tate Modern"')
def tate(world: World) -> None:
    world.store_all(LONDON_TRIP_FULL)
    world.now = datetime.fromisoformat("2026-07-08T07:00:00+02:00")
    world.open()
    assert world.shell.trip is not None
    [event] = [r for r in world.shell.trip.reservations if r.reference == "ESC-E1"]
    world.shell.open_detail(event)


@given("the empty editor of a new event")
def new_event_editor(world: World) -> None:
    world.open()
    world.add("event")


@when('the user adds a table for 4 at "Chez Paul", 8 rue de Charonne, Paris, at 20:00')
def add_table(world: World) -> None:
    world.open()
    world.add("restaurant")
    assert "New Restaurant" in texts(world.page.dialog)
    world.fill(
        name="Chez Paul",
        street="8 rue de Charonne",
        city="Paris",
        start_date="2027-07-08",
        start_time="20:00",
        party_size="4",
    )
    click(button(world.page.dialog, "Save"))


@when("the user sets its start to 14:00 and saves")
def set_start(world: World) -> None:
    assert world.page.appbar is not None
    click(tagged(world.page.appbar.actions, "edit", True))
    assert "Edit Event" in texts(world.page.dialog)
    world.fill(start_time="14:00")
    click(button(world.page.dialog, "Save"))


@when("the user fills only the start")
def only_start(world: World) -> None:
    world.fill(start_date="2027-07-09", start_time="20:00")


@then("the timeline shows it at 20:00 with the address")
def table_shown(world: World) -> None:
    assert world.page.dialog is None
    tables = [
        r
        for r in asyncio.run(world.store.reservations())
        if r.type == "FoodEstablishmentReservation"
    ]
    assert [t.raw["partySize"] for t in tables] == [4]
    asyncio.run(world.shell.close_detail())
    shown = " ".join(texts(world.shell.body))
    assert "Chez Paul" in shown and "20:00" in shown and "8 rue de Charonne" in shown


@then("the detail shows 14:00")
def shows_14(world: World) -> None:
    assert world.page.dialog is None
    assert any("14:00" in t for t in texts(world.shell.body))


@then('"Save" is insensitive and the editor says the name is required')
def name_required(world: World) -> None:
    assert button(world.page.dialog, "Save").disabled
    assert "The name is required." in texts(world.page.dialog)


# --- details ---


def test_the_restaurant_editor_has_kde_s_sections_and_a_party_size(world: World) -> None:
    world.open()
    world.add("restaurant")
    shown = texts(world.page.dialog)
    for title in ("Restaurant", "Address", "Contact", "Reservation", "Booking"):
        assert title in shown
    assert tagged(world.page.dialog, "field", "party_size").value == ""


def test_the_event_editor_reads_the_venue(world: World) -> None:
    tate(world)
    assert world.page.appbar is not None
    click(tagged(world.page.appbar.actions, "edit", True))
    dialog = world.page.dialog
    assert tagged(dialog, "field", "venue_name").value == "Tate Modern"
    assert tagged(dialog, "field", "venue_street").value == "Bankside"
    assert tagged(dialog, "field", "start_time").value == "11:00"  # London time
