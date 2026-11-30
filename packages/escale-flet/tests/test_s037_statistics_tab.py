"""S037 — the Statistics tab shows a year's figures, and the year can change."""

from __future__ import annotations

import asyncio
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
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
from escale_flet.statistics_view import NARROW_SPACE, number, weight
from escale_flet.testing import FakePage, tagged, texts


def train(ref: str, day: str) -> ExtractedReservation:
    def station(name: str, lat: float, lon: float, country: str) -> dict[str, Any]:
        return {
            "@type": "TrainStation",
            "name": name,
            "geo": {"@type": "GeoCoordinates", "latitude": lat, "longitude": lon},
            "address": {"@type": "PostalAddress", "addressCountry": country},
        }

    r = reservation_from_jsonld(
        {
            "@type": "TrainReservation",
            "reservationNumber": ref,
            "reservationFor": {
                "@type": "TrainTrip",
                "departureStation": station("Paris Gare de Lyon", 48.8443, 2.3744, "FR"),
                "arrivalStation": station("Lyon Part-Dieu", 45.7606, 4.8594, "FR"),
                "departureTime": f"{day}T08:00:00+01:00",
                "arrivalTime": f"{day}T10:00:00+01:00",
            },
        },
        ("d",),
    )
    assert r is not None
    return r


class World:
    def __init__(self, folder: Path) -> None:
        self.page = FakePage(width=1000)
        store = InMemoryReservationStore()
        found = [train("T1", "2025-03-02"), train("T2", "2026-03-02"), train("T3", "2026-06-02")]
        asyncio.run(store.add(Document("d", "t.pdf", "application/pdf"), found))
        account = Account(
            SettingsFile(folder / "s.json"), MemoryPasswords(), lambda *_: FakeNextcloud()
        )
        self.shell = Shell(
            store=store,
            account=account,
            clock=lambda: datetime.fromisoformat("2026-11-30T09:00:00+01:00"),
        )
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())
        self.shell.select(Tab.STATISTICS)

    def tile(self, label: str) -> list[str]:
        return texts(tagged(self.shell.body, "stat", label))


def test_this_year_is_shown_first(tmp_path: Path) -> None:
    world = World(tmp_path)
    assert world.tile("Trips")[1] == "2"
    choice = tagged(world.shell.body, "year_choice")
    assert choice.value == "2026"
    assert [o.key for o in choice.options] == ["2026", "2025", "all"]
    assert texts(tagged(world.shell.body, "mode", "train"))[0] == "Trains"


def test_picking_another_year(tmp_path: Path) -> None:
    world = World(tmp_path)
    choice = tagged(world.shell.body, "year_choice")
    choice.value = "2025"
    choice.on_select(SimpleNamespace(control=choice))
    assert world.tile("Trips")[1] == "1"
    choice = tagged(world.shell.body, "year_choice")
    choice.value = "all"
    choice.on_select(SimpleNamespace(control=choice))
    assert world.tile("Trips")[1] == "3"
    assert world.tile("Countries")[1:] == ["1", "FR"]


def test_the_note_says_where_the_factors_come_from(tmp_path: Path) -> None:
    world = World(tmp_path)
    assert any("KDE Itinerary" in t and "train 14" in t for t in texts(world.shell.body))


def test_without_trips_the_tab_stays_empty(tmp_path: Path) -> None:
    page = FakePage(width=1000)
    account = Account(
        SettingsFile(tmp_path / "s.json"), MemoryPasswords(), lambda *_: FakeNextcloud()
    )
    shell = Shell(store=InMemoryReservationStore(), account=account)
    shell.mount(cast(ft.Page, page))
    asyncio.run(shell.refresh())
    shell.select(Tab.STATISTICS)
    assert "No statistics yet" in texts(shell.body)


def test_numbers_are_written_for_people() -> None:
    assert number(1234.4) == f"1{NARROW_SPACE}234"
    assert weight(97.2) == "97 kg"
    assert weight(12_400) == "12 t"
