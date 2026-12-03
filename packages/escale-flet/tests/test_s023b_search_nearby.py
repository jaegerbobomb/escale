"""S023b — Search stays nearby in OpenStreetMap."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core.extraction import Document
from escale_core.importer import reservation_from_jsonld
from escale_core.osm import Candidate
from escale_core.settings import NetworkSources, SettingsFile
from escale_core.sources import OSM_PLACES
from escale_core.store import InMemoryReservationStore
from escale_flet.demo import LONDON_TRIP
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, button, click, tagged, texts

scenarios("S023b.feature")

LEAVES = datetime.fromisoformat(LONDON_TRIP[0]["reservationFor"]["departureTime"])
HOUSES = [
    Candidate(
        name=f"House {n}",
        kind="Guest house",
        street=f"{n} Gower Street",
        city="London",
        latitude="51.52",
        longitude="-0.13",
        distance=d,
    )
    for n, d in ((1, 350.0), (2, 1200.0), (3, 1900.0))
]


class FakePlaces:
    def __init__(self) -> None:
        self.asked: list[tuple[str, int]] = []
        self.down = False

    async def search(self, name: str, town: str) -> list[Candidate]:
        return []

    async def find(self, name: str, town: str) -> list[Candidate]:
        return []

    async def nearby(self, place: str, radius: int) -> list[Candidate]:
        self.asked.append((place, radius))
        if self.down:
            raise OSError("unreachable")
        return [h for h in HOUSES if (h.distance or 0) <= radius]


class World:
    def __init__(self, folder: Path) -> None:
        self.page = FakePage(width=1000)
        self.store = InMemoryReservationStore()
        self.sources = NetworkSources(SettingsFile(folder / "settings.json"))
        self.places = FakePlaces()
        found = [reservation_from_jsonld(e, ("d",)) for e in LONDON_TRIP]
        asyncio.run(
            self.store.add(Document("d", "t.pdf", "application/pdf"), [r for r in found if r])
        )

    def open(self) -> None:
        self.shell = Shell(
            store=self.store,
            clock=lambda: LEAVES - timedelta(hours=3),
            sources=self.sources,
            places=self.places,
        )
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())

    def add_stay(self) -> None:
        [menu] = [c for c in self.shell.add_button.controls if isinstance(c, ft.PopupMenuButton)]
        [item] = [i for i in menu.items if cast(ft.Text, i.content).value == "Add a booking…"]
        click(item)
        click(tagged(self.page.dialog, "manual_kind", "stay"))

    def search(self) -> None:
        asyncio.run(button(self.page.dialog, "Search").on_click(None))


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


@given('the source "Places from OpenStreetMap" is enabled')
def enabled(world: World) -> None:
    world.sources.set(OSM_PLACES, True)


@given("OpenStreetMap has three guest houses within 2 km of the trip's destination")
def three_houses(world: World) -> None:
    assert all((h.distance or 0) < 2000 for h in HOUSES)


@when("the user searches stays nearby")
def search_nearby(world: World) -> None:
    world.open()
    world.add_stay()
    assert tagged(world.page.dialog, "field", "near").value == "London"  # the destination
    world.search()


@then("the three guest houses are listed with their distance")
def listed(world: World) -> None:
    shown = texts(world.page.dialog)
    assert world.places.asked == [("London", 2000)]
    for name, distance in (("House 1", "350 m"), ("House 2", "1.2 km"), ("House 3", "1.9 km")):
        assert name in shown
        assert any(distance in t for t in shown), shown


@then("choosing one opens the stay editor with its name and address")
def opens_editor(world: World) -> None:
    asyncio.run(tagged(world.page.dialog, "candidate", 0).on_click(None))
    dialog = world.page.dialog
    assert "New Stay" in texts(dialog)
    assert tagged(dialog, "field", "name").value == "House 1"
    assert tagged(dialog, "field", "street").value == "1 Gower Street"
    assert tagged(dialog, "field", "check_in_date").value == ""
    assert len(world.page.dialogs) == 1


# --- details ---


def test_without_the_source_stay_opens_the_editor_directly(world: World) -> None:
    world.open()
    world.add_stay()
    assert "New Stay" in texts(world.page.dialog)
    assert world.places.asked == []


def test_enter_by_hand_opens_the_empty_editor(world: World) -> None:
    enabled(world)
    world.open()
    world.add_stay()
    click(button(world.page.dialog, "Enter by hand"))
    assert "New Stay" in texts(world.page.dialog)
    assert tagged(world.page.dialog, "field", "name").value == ""
    assert world.places.asked == []


def test_search_wider_doubles_the_radius(world: World) -> None:
    enabled(world)
    world.open()
    world.add_stay()
    field: Any = tagged(world.page.dialog, "field", "near")
    field.value = "King's Cross"
    field.on_change(None)
    world.search()
    asyncio.run(button(world.page.dialog, "Search wider (4 km)").on_click(None))
    assert world.places.asked == [("King's Cross", 2000), ("King's Cross", 4000)]


def test_an_unreachable_service_says_so(world: World) -> None:
    enabled(world)
    world.places.down = True
    world.open()
    world.add_stay()
    world.search()
    assert "OpenStreetMap could not be reached." in texts(world.page.dialog)


def test_the_search_follows_the_window_across_450_px(world: World) -> None:
    enabled(world)
    world.open()
    world.add_stay()
    world.search()
    world.page.width = 380
    world.shell.resize(380)
    assert isinstance(world.page.dialog, ft.BottomSheet)
    assert len(world.page.dialogs) == 1
    assert "House 1" in texts(world.page.dialog)  # the results are kept
