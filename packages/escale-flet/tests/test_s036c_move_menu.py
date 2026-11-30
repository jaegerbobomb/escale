"""S036c — "Move to Another Trip…" in a booking's detail."""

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
from escale_flet.shell import Shell, Tab
from escale_flet.testing import FakePage, click, tagged, texts, walk


def stay(ref: str, town: str, day: str) -> ExtractedReservation:
    r = reservation_from_jsonld(
        {
            "@type": "LodgingReservation",
            "reservationNumber": ref,
            "reservationFor": {
                "@type": "LodgingBusiness",
                "name": f"Hotel {ref}",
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
    def __init__(self, folder: Path, width: float = 1000) -> None:
        self.page = FakePage(width=width)
        self.store = InMemoryReservationStore()
        found = [
            stay("L1", "Lyon", "07-03"),
            stay("L2", "Lyon", "07-04"),
            stay("A1", "Annecy", "07-15"),
        ]
        asyncio.run(self.store.add(Document("d", "t.pdf", "application/pdf"), found))
        account = Account(
            SettingsFile(folder / "s.json"), MemoryPasswords(), lambda *_: FakeNextcloud()
        )
        self.shell = Shell(
            store=self.store,
            account=account,
            clock=lambda: datetime.fromisoformat("2027-07-01T09:00:00+02:00"),
        )
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())

    def open_menu_entry(self) -> None:
        assert self.page.appbar is not None
        menu = tagged(self.page.appbar.actions, "booking_menu")
        [item] = [i for i in menu.items if i.content.value == "Move to Another Trip…"]
        click(item)


def test_move_a_booking_to_another_trip(tmp_path: Path) -> None:
    world = World(tmp_path)
    lyon = world.shell.trip
    assert lyon is not None and [r.reference for r in lyon.reservations] == ["L1", "L2"]
    world.shell.open_detail(lyon.reservations[1])
    world.open_menu_entry()
    dialog: Any = world.page.dialog
    assert isinstance(dialog, ft.AlertDialog)
    assert "Annecy" in texts(dialog) and "Lyon" not in texts(dialog)
    click(tagged(dialog, "move_to", 0))
    assert [[r.reference for r in t.reservations] for t in world.shell.trips] == [
        ["L1"],
        ["L2", "A1"],
    ]
    assert world.shell.detail is None
    assert any("Moved to Annecy." in t for t in texts(world.page.dialog))


def test_from_my_trips_the_trip_stays_open(tmp_path: Path) -> None:
    world = World(tmp_path)
    world.shell.select(Tab.TRIPS)
    world.shell.open_trip(world.shell.trips[0])
    world.shell.open_detail(world.shell.trips[0].reservations[1])
    world.open_menu_entry()
    click(tagged(world.page.dialog, "move_to", 0))
    assert world.shell.browsed is not None
    assert [r.reference for r in world.shell.browsed.reservations] == ["L1"]


def test_without_another_trip_there_is_no_menu(tmp_path: Path) -> None:
    world = World(tmp_path)
    asyncio.run(world.store.pin_trip(asyncio.run(world.store.reservations()), "one"))
    asyncio.run(world.shell.refresh())
    assert world.shell.trip is not None
    world.shell.open_detail(world.shell.trip.reservations[0])
    assert world.page.appbar is not None
    actions = world.page.appbar.actions or []
    found = [c for a in actions for c in walk(a) if isinstance(c.data, dict)]
    assert not [c for c in found if c.data.get("booking_menu")]


def test_on_a_phone_it_is_a_sheet_and_follows_the_window(tmp_path: Path) -> None:
    world = World(tmp_path, width=400)
    lyon = world.shell.trip
    assert lyon is not None
    world.shell.open_detail(lyon.reservations[1])
    world.open_menu_entry()
    assert isinstance(world.page.dialog, ft.BottomSheet)
    world.page.resize(1000)
    assert isinstance(world.page.dialog, ft.AlertDialog) and len(world.page.dialogs) == 1
