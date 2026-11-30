"""S036d — "Delete this trip…" in the main menu, after a confirmation."""

from __future__ import annotations

import asyncio
from datetime import datetime
from pathlib import Path
from typing import cast

import flet as ft

from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.extraction import Document, ExtractedReservation
from escale_core.importer import reservation_from_jsonld
from escale_core.passwords import MemoryPasswords
from escale_core.settings import SettingsFile
from escale_core.store import InMemoryReservationStore
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, button, click, tagged, texts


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
    def __init__(self, folder: Path) -> None:
        self.page = FakePage(width=1000)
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

    def delete(self) -> None:
        assert self.page.appbar is not None
        menu = tagged(self.page.appbar.actions, "primary_menu")
        [item] = [i for i in menu.items if i.content.value == "Delete this trip…"]
        click(item)


def test_delete_the_trip_shown_after_a_confirmation(tmp_path: Path) -> None:
    world = World(tmp_path)
    world.delete()
    dialog = world.page.dialog
    assert isinstance(dialog, ft.AlertDialog)
    assert "Delete Lyon?" in texts(dialog)
    assert any("Its 2 bookings are deleted" in t for t in texts(dialog))
    click(button(dialog, "Delete"))
    assert [t.name for t in world.shell.trips] == ["Annecy"]
    assert sorted(r.reference or "" for r in asyncio.run(world.store.reservations())) == ["A1"]
    assert any("Deleted Lyon." in t for t in texts(world.page.dialog))


def test_cancel_keeps_the_trip(tmp_path: Path) -> None:
    world = World(tmp_path)
    world.delete()
    click(button(world.page.dialog, "Cancel"))
    assert [t.name for t in world.shell.trips] == ["Lyon", "Annecy"]
    assert world.page.dialog is None or not isinstance(world.page.dialog, ft.AlertDialog)
