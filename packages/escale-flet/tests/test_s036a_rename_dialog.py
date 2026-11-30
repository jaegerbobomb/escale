"""S036a — "Rename this trip…" in the main menu."""

from __future__ import annotations

import asyncio
from datetime import datetime
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest

from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.extraction import Document
from escale_core.importer import reservation_from_jsonld
from escale_core.passwords import MemoryPasswords
from escale_core.settings import SettingsFile
from escale_core.store import InMemoryReservationStore
from escale_flet.demo import LONDON_TRIP
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, button, click, tagged, texts


class World:
    def __init__(self, folder: Path, width: float = 1000) -> None:
        self.page = FakePage(width=width)
        self.store = InMemoryReservationStore()
        found = [reservation_from_jsonld(e, ("d",)) for e in LONDON_TRIP]
        asyncio.run(
            self.store.add(Document("d", "t.pdf", "application/pdf"), [r for r in found if r])
        )
        account = Account(
            SettingsFile(folder / "s.json"), MemoryPasswords(), lambda *_: FakeNextcloud()
        )
        self.shell = Shell(
            store=self.store,
            account=account,
            clock=lambda: datetime.fromisoformat("2026-07-08T07:00:00+02:00"),
        )
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())

    def rename(self, name: str) -> Any:
        assert self.page.appbar is not None
        menu = tagged(self.page.appbar.actions, "primary_menu")
        [item] = [i for i in menu.items if i.content.value == "Rename this trip…"]
        click(item)
        field = tagged(self.page.dialog, "field", "trip_name")
        assert field.value == "London"
        field.value = name
        click(button(self.page.dialog, "Rename"))


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


def test_rename_the_trip_shown(world: World) -> None:
    world.rename("Wedding")
    assert world.shell.trip is not None and world.shell.trip.name == "Wedding"
    assert "Wedding" in texts(world.shell.body)
    assert list(asyncio.run(world.store.trip_names()).values()).count("Wedding") >= 1


def test_an_empty_name_gives_the_town_back(world: World) -> None:
    world.rename("Wedding")
    world.page.dialogs.clear()
    assert world.page.appbar is not None
    menu = tagged(world.page.appbar.actions, "primary_menu")
    [item] = [i for i in menu.items if i.content.value == "Rename this trip…"]
    click(item)
    field = tagged(world.page.dialog, "field", "trip_name")
    assert field.value == "Wedding"
    field.value = ""
    click(button(world.page.dialog, "Rename"))
    assert world.shell.trip is not None and world.shell.trip.name == "London"


def test_on_a_phone_it_is_a_sheet(tmp_path: Path) -> None:
    world = World(tmp_path, width=400)
    assert world.page.appbar is not None
    menu = tagged(world.page.appbar.actions, "primary_menu")
    [item] = [i for i in menu.items if i.content.value == "Rename this trip…"]
    click(item)
    assert isinstance(world.page.dialog, ft.BottomSheet)


def test_it_follows_the_window_and_keeps_what_was_typed(world: World) -> None:
    assert world.page.appbar is not None
    menu = tagged(world.page.appbar.actions, "primary_menu")
    [item] = [i for i in menu.items if i.content.value == "Rename this trip…"]
    click(item)
    tagged(world.page.dialog, "field", "trip_name").value = "Wed"
    world.page.resize(400)
    assert isinstance(world.page.dialog, ft.BottomSheet) and len(world.page.dialogs) == 1
    assert tagged(world.page.dialog, "field", "trip_name").value == "Wed"
