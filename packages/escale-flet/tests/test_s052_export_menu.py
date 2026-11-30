"""S052 — the main menu exports the trip shown, or every trip, as an ``.itinerary``."""

from __future__ import annotations

import asyncio
from datetime import datetime
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.extraction import Document
from escale_core.importer import reservation_from_jsonld
from escale_core.itinerary_file import read_itinerary
from escale_core.passwords import MemoryPasswords
from escale_core.settings import SettingsFile
from escale_core.store import InMemoryReservationStore
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, click, tagged, texts

scenarios("S052.feature")


def stay(ref: str, town: str, day: str) -> dict[str, Any]:
    return {
        "@type": "LodgingReservation",
        "reservationNumber": ref,
        "reservationFor": {
            "@type": "LodgingBusiness",
            "name": f"Hotel {town}",
            "address": {"@type": "PostalAddress", "addressLocality": town},
        },
        "checkinTime": f"2027-{day}T15:00:00+02:00",
        "checkoutTime": f"2027-{day}T23:00:00+02:00",
    }


class World:
    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.page = FakePage(width=1000)
        self.store = InMemoryReservationStore()
        self.saved: list[tuple[str, bytes]] = []
        for r in (stay("L1", "Lisbon", "07-03"), stay("B1", "Berlin", "09-15")):
            found = reservation_from_jsonld(r, ("d",))
            assert found is not None
            asyncio.run(self.store.add(Document("d", "t.pdf", "application/pdf"), [found]))

    async def save_file(self, name: str, content: bytes) -> bool:
        self.saved.append((name, content))
        return True

    def open(self) -> None:
        account = Account(
            SettingsFile(self.folder / "s.json"), MemoryPasswords(), lambda *_: FakeNextcloud()
        )
        self.shell = Shell(
            store=self.store,
            account=account,
            save_file=self.save_file,
            clock=lambda: datetime.fromisoformat("2027-07-01T09:00:00+02:00"),
        )
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())

    def menu(self, entry: str) -> None:
        assert self.page.appbar is not None
        menu = tagged(self.page.appbar.actions, "primary_menu")
        [item] = [i for i in menu.items if i.content.value == entry]
        click(item)

    def exported(self) -> list[str]:
        [(name, content)] = self.saved
        path = self.folder / name
        path.write_bytes(content)
        return sorted(r.reference or "" for r in read_itinerary(path).reservations)


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


@given("two trips, to Lisbon and to Berlin, with Lisbon shown")
def two_trips(world: World) -> None:
    world.open()
    assert world.shell.trip is not None and world.shell.trip.name == "Lisbon"


@when('the user chooses "Export this trip…" in the main menu')
def export_trip(world: World) -> None:
    world.menu("Export this trip…")


@when('the user chooses "Export all trips…" in the main menu')
def export_all(world: World) -> None:
    world.menu("Export all trips…")


@then("an .itinerary file with the Lisbon trip is saved")
def lisbon_saved(world: World) -> None:
    assert world.exported() == ["L1"]
    assert world.saved[0][0].endswith(".itinerary")


@then("an .itinerary file with both trips is saved")
def both_saved(world: World) -> None:
    assert world.exported() == ["B1", "L1"]


# --- details ---


def test_the_file_is_named_after_the_trip(world: World) -> None:
    two_trips(world)
    export_trip(world)
    assert world.saved[0][0] == "Lisbon 2027-07-03.itinerary"


def test_a_toast_says_what_was_exported(world: World) -> None:
    two_trips(world)
    export_all(world)
    assert any("Exported 2 trips" in t for t in texts(world.page.dialog)), texts(world.page.dialog)


def test_without_trips_there_is_nothing_to_export(tmp_path: Path) -> None:
    world = World(tmp_path)
    world.store = InMemoryReservationStore()
    world.open()
    assert world.page.appbar is not None
    menu = tagged(world.page.appbar.actions, "primary_menu")
    entries = [i.content.value for i in menu.items]
    assert "Export this trip…" not in entries and "Export all trips…" not in entries
