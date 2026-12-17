"""S036e — "Delete Booking…" in a booking's menu, after a confirmation."""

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
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, button, click, tagged, texts


def stay(ref: str, day: str) -> ExtractedReservation:
    r = reservation_from_jsonld(
        {
            "@type": "LodgingReservation",
            "reservationNumber": ref,
            "reservationFor": {
                "@type": "LodgingBusiness",
                "name": f"Hotel {ref}",
                "address": {"@type": "PostalAddress", "addressLocality": "Lyon"},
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
        found = [stay("L1", "07-03"), stay("L2", "07-04")]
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
        trip = self.shell.trip
        assert trip is not None and len(trip.reservations) == 2
        self.shell.open_detail(trip.reservations[0])

    def entries(self) -> list[str]:
        assert self.page.appbar is not None
        menu = tagged(self.page.appbar.actions, "booking_menu")
        return [i.content.value for i in menu.items]

    def delete(self) -> Any:
        assert self.page.appbar is not None
        menu = tagged(self.page.appbar.actions, "booking_menu")
        [item] = [i for i in menu.items if i.content.value == "Delete Booking…"]
        click(item)
        return self.page.dialog


def test_delete_one_booking_after_a_confirmation(tmp_path: Path) -> None:
    world = World(tmp_path)
    # no other trip: nowhere to move it (S088: a document can be added)
    assert world.entries() == ["Add Document…", "Delete Booking…"]
    dialog = world.delete()
    assert isinstance(dialog, ft.AlertDialog)
    assert "Delete Hotel L1?" in texts(dialog)
    click(button(dialog, "Delete"))
    assert world.shell.detail is None
    assert world.shell.trip is not None
    assert [r.reference for r in world.shell.trip.reservations] == ["L2"]
    assert any("Deleted Hotel L1." in t for t in texts(world.page.dialog))


def test_cancel_keeps_the_booking(tmp_path: Path) -> None:
    world = World(tmp_path)
    click(button(world.delete(), "Cancel"))
    assert len(asyncio.run(world.store.reservations())) == 2
    assert world.shell.detail is not None
