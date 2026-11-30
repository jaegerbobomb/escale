"""S036b — "Merge with previous/next trip" and "Split trip…" in the main menu."""

from __future__ import annotations

import asyncio
from datetime import datetime
from pathlib import Path
from typing import Any, cast

import flet as ft

from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.extraction import Document, ExtractedReservation
from escale_core.importer import reservation_from_jsonld
from escale_core.passwords import MemoryPasswords
from escale_core.settings import SettingsFile
from escale_core.store import InMemoryReservationStore
from escale_flet.demo import LONDON_TRIP
from escale_flet.shell import Shell, Tab
from escale_flet.testing import FakePage, click, tagged, texts, walk


def stay(ref: str, town: str, day: str) -> ExtractedReservation:
    r = reservation_from_jsonld(
        {
            "@type": "LodgingReservation",
            "reservationNumber": ref,
            "reservationFor": {
                "@type": "LodgingBusiness",
                "name": f"Hotel {town}",
                "address": {"@type": "PostalAddress", "addressLocality": town},
            },
            "checkinTime": f"2027-{day}T15:00:00+02:00",
            "checkoutTime": f"2027-{day}T23:00:00+02:00",
        },
        ("d",),
    )
    assert r is not None
    return r


class World:
    def __init__(
        self, folder: Path, found: list[ExtractedReservation], now: str, width: float = 1000
    ) -> None:
        self.page = FakePage(width=width)
        self.store = InMemoryReservationStore()
        asyncio.run(self.store.add(Document("d", "t.pdf", "application/pdf"), found))
        account = Account(
            SettingsFile(folder / "s.json"), MemoryPasswords(), lambda *_: FakeNextcloud()
        )
        self.shell = Shell(
            store=self.store, account=account, clock=lambda: datetime.fromisoformat(now)
        )
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())

    def entries(self) -> list[str]:
        assert self.page.appbar is not None
        menu = tagged(self.page.appbar.actions, "primary_menu")
        return [i.content.value for i in menu.items]

    def menu(self, entry: str) -> None:
        assert self.page.appbar is not None
        menu = tagged(self.page.appbar.actions, "primary_menu")
        [item] = [i for i in menu.items if i.content.value == entry]
        click(item)


def two_trips(folder: Path) -> World:
    found = [stay("L1", "Lisbon", "07-03"), stay("B1", "Berlin", "07-15")]
    return World(folder, found, "2027-07-01T09:00:00+02:00")


def london(folder: Path, width: float = 1000) -> World:
    found = [r for r in (reservation_from_jsonld(e, ("d",)) for e in LONDON_TRIP) if r]
    return World(folder, found, "2026-07-08T07:00:00+02:00", width)


def test_merge_with_the_next_trip(tmp_path: Path) -> None:
    world = two_trips(tmp_path)
    assert world.shell.trip is not None and world.shell.trip.name == "Lisbon"
    entries = world.entries()
    assert "Merge with next trip" in entries and "Merge with previous trip" not in entries
    world.menu("Merge with next trip")
    assert len(world.shell.trips) == 1
    assert [r.reference for r in world.shell.trips[0].reservations] == ["L1", "B1"]
    assert any("Trips merged." in t for t in texts(world.page.dialog))


def test_merge_with_the_previous_trip_from_my_trips(tmp_path: Path) -> None:
    world = two_trips(tmp_path)
    berlin = world.shell.trips[1]
    world.shell.select(Tab.TRIPS)
    world.shell.open_trip(berlin)
    assert "Merge with previous trip" in world.entries()
    world.menu("Merge with previous trip")
    assert world.shell.browsed is not None
    assert [r.reference for r in world.shell.browsed.reservations] == ["L1", "B1"]


def test_split_a_trip(tmp_path: Path) -> None:
    world = london(tmp_path)
    trip = world.shell.trip
    assert trip is not None and len(trip.reservations) == 3
    assert "Split trip…" in world.entries()
    world.menu("Split trip…")
    dialog: Any = world.page.dialog
    assert isinstance(dialog, ft.AlertDialog)
    choices = [c for c in walk(dialog) if isinstance(c.data, dict) and "jump" in c.data]
    assert len(choices) == 2  # every booking but the first
    click(choices[1])  # the third booking starts the new trip
    assert [len(t.reservations) for t in world.shell.trips] == [2, 1]
    assert world.shell.trip is not None and len(world.shell.trip.reservations) == 2
    assert any("Trip split." in t for t in texts(world.page.dialog))


def test_a_single_booking_is_not_split(tmp_path: Path) -> None:
    world = two_trips(tmp_path)
    assert "Split trip…" not in world.entries()


def test_on_a_phone_the_split_is_a_sheet_and_follows_the_window(tmp_path: Path) -> None:
    world = london(tmp_path, width=400)
    world.menu("Split trip…")
    assert isinstance(world.page.dialog, ft.BottomSheet)
    world.page.resize(1000)
    assert isinstance(world.page.dialog, ft.AlertDialog) and len(world.page.dialogs) == 1
