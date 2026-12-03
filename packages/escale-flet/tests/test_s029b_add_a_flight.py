"""S029b — "Add → Add a booking… → Flight": airports by IATA code, times in their zone."""

from __future__ import annotations

import asyncio
import time
from collections.abc import Iterator
from datetime import datetime
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core.adapters.fake_extractor import FakeExtractor
from escale_core.importer import Importer
from escale_core.store import InMemoryReservationStore
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, button, click, tagged, texts

scenarios("S029b.feature")

NOW = datetime.fromisoformat("2027-03-01T09:00:00+01:00")


@pytest.fixture(autouse=True)
def tokyo(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """A device far from both airports: the times must not take its offset."""
    monkeypatch.setenv("TZ", "Asia/Tokyo")
    time.tzset()
    yield
    monkeypatch.undo()
    time.tzset()


class World:
    def __init__(self) -> None:
        self.page = FakePage(width=1000)
        self.store = InMemoryReservationStore()
        self.shell = Shell(
            importer=Importer(FakeExtractor([]), self.store), store=self.store, clock=lambda: NOW
        )
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())

    def type_in(self, name: str, value: str) -> None:
        field = tagged(self.page.dialog, "field", name)
        field.value = value
        field.on_change(None)


@given('the flight editor opened from "Add → Flight"', target_fixture="world")
def editor() -> World:
    world = World()
    [menu] = [c for c in world.shell.add_button.controls if isinstance(c, ft.PopupMenuButton)]
    [item] = [i for i in menu.items if cast(ft.Text, i.content).value == "Add a booking…"]
    click(item)
    click(tagged(world.page.dialog, "manual_kind", "flight"))
    assert "New Flight" in texts(world.page.dialog)
    return world


@when('the user types "XQZ" as the departure airport')
def unknown(world: World) -> None:
    world.type_in("departure_airport", "XQZ")


@then("the editor says the airport code is unknown and cannot save")
def refused(world: World) -> None:
    shown = texts(world.page.dialog)
    assert "Unknown airport code: XQZ." in shown
    assert button(world.page.dialog, "Save").disabled


@when("the user enters AF 718 from CDG to LHR with its times and saves")
def enters(world: World) -> None:
    for name, value in (
        ("flight_number", "AF 718"),
        ("departure_airport", "cdg"),
        ("departure_date", "2027-03-12"),
        ("departure_time", "10:25"),
        ("arrival_airport", "LHR"),
        ("arrival_date", "2027-03-12"),
        ("arrival_time", "10:45"),
    ):
        world.type_in(name, value)
    assert tagged(world.page.dialog, "field", "departure_airport").helper == (
        "Paris-Charles de Gaulle Airport"
    )
    save: Any = button(world.page.dialog, "Save")
    assert not save.disabled
    asyncio.run(save.on_click(None))


@then("the flight is in the timeline with Paris and London times")
def timeline(world: World) -> None:
    [flight] = asyncio.run(world.store.reservations())
    assert flight.type == "FlightReservation"
    assert flight.departure is not None and flight.departure.code == "CDG"
    assert flight.departure.time == datetime.fromisoformat("2027-03-12T10:25:00+01:00")
    assert flight.arrival is not None and flight.arrival.code == "LHR"
    assert flight.arrival.time == datetime.fromisoformat("2027-03-12T10:45:00+00:00")
    shown = texts(world.page)
    assert "10:25" in shown and "10:45" in shown


def test_about_credits_the_airport_data() -> None:
    """The time zones come from OpenStreetMap data (ODbL): About says so."""
    from escale_flet.about import about_dialog

    shown = " ".join(texts(about_dialog(lambda _: None, lambda _: None)))
    assert "Wikidata (CC0)" in shown and "OpenStreetMap contributors (ODbL)" in shown
