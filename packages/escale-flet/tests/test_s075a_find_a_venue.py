"""S075a — Find an event's or a table's place in OpenStreetMap."""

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
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, action, tagged, texts, walk

scenarios("S075a.feature")

START = datetime.fromisoformat("2027-07-08T16:00:00+00:00")
BANDIA = Candidate(
    name="Réserve naturelle de Bandia",
    kind="Nature reserve",
    city="Bandia",
    country="SN",
    latitude="14.5891",
    longitude="-17.0094",
    osm_url="https://www.openstreetmap.org/way/4242",
)
FIND = "Find in OpenStreetMap…"
MAP = "Open in a map app"


class FakePlaces:
    def __init__(self) -> None:
        self.asked: list[tuple[str, str]] = []

    async def search(self, name: str, town: str) -> list[Candidate]:
        return []

    async def find(self, name: str, town: str) -> list[Candidate]:
        self.asked.append((name, town))
        return [BANDIA]

    async def nearby(self, place: str, radius: int) -> list[Candidate]:
        return []


class World:
    def __init__(self, folder: Path) -> None:
        self.page = FakePage(width=1000)
        self.store = InMemoryReservationStore()
        self.sources = NetworkSources(SettingsFile(folder / "settings.json"))
        self.places = FakePlaces()

    def event(self, **venue: Any) -> None:
        element = {
            "@type": "EventReservation",
            "reservationNumber": "E1",
            "reservationFor": {
                "@type": "Event",
                "name": "Safari",
                "startDate": START.isoformat(),
                "location": {"@type": "Place", **venue},
            },
        }
        r = reservation_from_jsonld(element, ("d",))
        assert r is not None
        asyncio.run(self.store.add(Document("d", "e.pdf", "application/pdf"), [r]))

    def open(self) -> None:
        self.shell = Shell(
            store=self.store,
            clock=lambda: START - timedelta(hours=3),
            sources=self.sources,
            places=self.places,
        )
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())

    def open_detail(self) -> None:
        self.open()
        assert self.shell.trip is not None
        self.shell.open_detail(self.shell.trip.reservations[0])

    def pick(self, index: int) -> None:
        asyncio.run(tagged(self.page.dialog, "candidate", index).on_click(None))

    def venue(self) -> dict[str, Any]:
        [r] = asyncio.run(self.store.reservations())
        place = r.raw["reservationFor"]["location"]
        assert isinstance(place, dict)
        return place

    def editing(self) -> bool:
        return hasattr(self, "shell") and self.shell.editing

    def actions(self) -> list[str]:
        return texts(self.shell.body)


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


@given('an event at "Philharmonie de Paris, 221 avenue Jean-Jaurès, Paris"')
def philharmonie(world: World) -> None:
    address = {"streetAddress": "221 avenue Jean-Jaurès", "addressLocality": "Paris"}
    world.event(name="Philharmonie de Paris", address=address)


@when("the user opens its detail")
def opens_detail(world: World) -> None:
    world.open_detail()


@then('it offers "Open in a map app"')
@then('its detail offers "Open in a map app"')
def offers_map(world: World) -> None:
    if world.shell.detail is None:
        world.open_detail()
    assert MAP in world.actions()


@given('the source "Places from OpenStreetMap" is on')
def source_on(world: World) -> None:
    world.sources.set(OSM_PLACES, True)


@given('the source "Places from OpenStreetMap" is off')
def source_off(world: World) -> None:
    world.sources.set(OSM_PLACES, False)


@given('an event at "Réserve naturelle de Bandia" with no address')
def bandia(world: World) -> None:
    world.event(name="Réserve naturelle de Bandia")


@when('the user chooses "Find in OpenStreetMap…" and picks the reserve')
def find_and_pick(world: World) -> None:
    if world.editing():
        asyncio.run(tagged(world.page.dialog, "find", "venue_name").on_click(None))
    else:
        world.open_detail()
        assert MAP not in world.actions()  # no address, no coordinates yet
        asyncio.run(action(world.shell.body, FIND).on_click(None))
    assert world.places.asked == [("Réserve naturelle de Bandia", "")]
    assert "Nature reserve · Bandia, Senegal" in texts(world.page.dialog)
    world.pick(0)


@then("the event's place has the reserve's coordinates and town")
def located(world: World) -> None:
    venue = world.venue()
    assert venue["geo"]["latitude"] == pytest.approx(14.5891)
    assert venue["address"]["addressLocality"] == "Bandia"
    assert venue["sameAs"] == BANDIA.osm_url
    world.shell.detail = None  # read the detail afresh


@given('the editor of a new event with the venue "Réserve naturelle de Bandia"')
def new_event(world: World) -> None:
    world.open()
    world.shell._on_manual_kind("event")
    tagged(world.page.dialog, "field", "venue_name").value = "Réserve naturelle de Bandia"


@then("the editor's town and coordinates are the reserve's")
def editor_filled(world: World) -> None:
    editor = world.page.dialog
    assert editor is not None and "editor" in editor.data
    values = editor.data["values"]()
    assert (values.venue_city, values.venue_latitude) == ("Bandia", "14.5891")
    assert values.venue_name == "Réserve naturelle de Bandia"
    assert tagged(editor, "field", "venue_city").value == "Bandia"


@when("the user opens an event's detail with no coordinates")
def opens_bandia(world: World) -> None:
    world.event(name="Réserve naturelle de Bandia")
    world.open_detail()


@then('it does not offer "Find in OpenStreetMap…"')
def no_find(world: World) -> None:
    assert FIND not in world.actions()


def test_a_table_offers_both(world: World) -> None:
    world.sources.set(OSM_PLACES, True)
    element = {
        "@type": "FoodEstablishmentReservation",
        "startTime": START.isoformat(),
        "reservationFor": {
            "@type": "FoodEstablishment",
            "name": "Chez Fatou",
            "address": {"@type": "PostalAddress", "addressLocality": "Mbour"},
        },
    }
    r = reservation_from_jsonld(element, ("d",))
    assert r is not None
    asyncio.run(world.store.add(Document("d", "t.pdf", "application/pdf"), [r]))
    world.open_detail()
    assert {FIND, MAP} <= set(world.actions())
    asyncio.run(action(world.shell.body, FIND).on_click(None))
    assert world.places.asked == [("Chez Fatou", "Mbour")]


def test_the_editor_has_no_find_button_with_the_source_off(world: World) -> None:
    world.open()
    world.shell._on_manual_kind("event")
    found = [c for c in walk(world.page.dialog) if isinstance(c.data, dict) and "find" in c.data]
    assert found == []


def test_the_candidates_stay_above_the_editor_when_the_window_narrows(world: World) -> None:
    world.sources.set(OSM_PLACES, True)
    world.open()
    world.shell._on_manual_kind("event")
    editor = world.page.dialog
    tagged(editor, "field", "venue_name").value = "Réserve naturelle de Bandia"
    asyncio.run(tagged(editor, "find", "venue_name").on_click(None))
    world.shell.resize(380)
    assert "Nature reserve · Bandia, Senegal" in texts(world.page.dialog)
    assert editor in world.page.dialogs
    world.pick(0)
    rebuilt = world.page.dialog  # the editor, now a bottom sheet, with the place filled
    assert isinstance(rebuilt, ft.BottomSheet) and world.page.dialogs == [rebuilt]
    assert tagged(rebuilt, "field", "venue_city").value == "Bandia"
    assert tagged(rebuilt, "field", "venue_name").value == "Réserve naturelle de Bandia"
