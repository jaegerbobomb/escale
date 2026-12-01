"""S054 — "Show on a map…": the trip's places as KML, for the maps app."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, cast

import flet as ft
from pytest_bdd import given, scenarios, then, when

from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.extraction import Document
from escale_core.importer import reservation_from_jsonld
from escale_core.passwords import MemoryPasswords
from escale_core.settings import SettingsFile
from escale_core.store import InMemoryReservationStore
from escale_flet.demo import LONDON_TRIP, with_geo
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, click, tagged, texts

scenarios("S054.feature")

LEAVES = datetime.fromisoformat(LONDON_TRIP[0]["reservationFor"]["departureTime"])
HOTEL_GEO = {"@type": "GeoCoordinates", "latitude": 51.5178, "longitude": -0.1192}


class World:
    def __init__(self, folder: Path, elements: list[dict[str, Any]], phone: bool = False) -> None:
        platform = ft.PagePlatform.ANDROID if phone else ft.PagePlatform.LINUX
        self.page = FakePage(width=1000, platform=platform)
        store = InMemoryReservationStore()
        found = [reservation_from_jsonld(e, ("d",)) for e in elements]
        asyncio.run(store.add(Document("d", "t.pdf", "application/pdf"), [r for r in found if r]))
        self.saved: list[tuple[str, bytes]] = []
        self.shared: list[tuple[Path, str]] = []

        async def save_file(name: str, content: bytes) -> bool:
            self.saved.append((name, content))
            return True

        account = Account(
            SettingsFile(folder / "s.json"), MemoryPasswords(), lambda *_: FakeNextcloud()
        )
        self.shell = Shell(
            store=store,
            account=account,
            save_file=save_file,
            clock=lambda: LEAVES - timedelta(hours=1),
        )

        async def share_file(path: Path, mime_type: str) -> None:
            self.shared.append((path, mime_type))

        self.shell.share_file = share_file
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())

    def menu(self, entry: str) -> None:
        assert self.page.appbar is not None
        menu = tagged(self.page.appbar.actions, "primary_menu")
        [item] = [i for i in menu.items if i.content.value == entry]
        click(item)


def london(geo: bool) -> list[dict[str, Any]]:
    elements = with_geo(LONDON_TRIP) if geo else list(LONDON_TRIP)
    if geo:
        hotel = dict(elements[1])
        hotel["reservationFor"] = dict(hotel["reservationFor"], geo=HOTEL_GEO)
        elements[1] = hotel
    return elements


@given(
    "a trip Paris → London with a stay in London, the stations with coordinates",
    target_fixture="world",
)
def with_places(tmp_path: Path) -> World:
    return World(tmp_path, london(geo=True))


@given("a trip whose places have no coordinates", target_fixture="world")
def without(tmp_path: Path) -> World:
    return World(tmp_path, london(geo=False))


@when('the user chooses "Show on a map…"')
def show(world: World) -> None:
    world.menu("Show on a map…")


@then("a KML file holds the two stations and the hotel as placemarks")
def placemarks(world: World) -> None:
    [(name, content)] = world.saved
    assert name.endswith(".kml")
    for place in (b"Paris Gare du Nord", b"London St Pancras", b"The Hoxton, Holborn"):
        assert place in content


@then("a line from Paris to London")
def line(world: World) -> None:
    [(_, content)] = world.saved
    assert b"<LineString><coordinates>2.3553,48.8809 -0.1263,51.5319" in content


@then("Escale says no place of the trip has coordinates and shares nothing")
def nothing(world: World) -> None:
    assert world.saved == [] and world.shared == []
    assert any("No place of this trip has coordinates" in t for t in texts(world.page.dialog))


# --- details ---


def test_on_a_phone_the_file_goes_through_the_share_sheet(tmp_path: Path) -> None:
    world = World(tmp_path, london(geo=True), phone=True)
    world.menu("Show on a map…")
    [(path, mime_type)] = world.shared
    assert path.suffix == ".kml" and b"<kml" in path.read_bytes()
    assert mime_type == "application/vnd.google-earth.kml+xml"
    assert world.saved == []
