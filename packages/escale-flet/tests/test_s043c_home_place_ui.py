"""S043c — Preferences, Home: the home place, found by address through Transitous."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.home_place import FinderUnreachable, GatedFinder, HomePlace
from escale_core.passwords import MemoryPasswords
from escale_core.settings import NetworkSources, SettingsFile
from escale_core.sources import TRANSIT_LIVE
from escale_core.store import InMemoryReservationStore
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, click, tagged, texts, walk

scenarios("S043c.feature")

RIVOLI = HomePlace("10 Rue de Rivoli, Paris", 48.8556, 2.3602)
OTHER = HomePlace("10 Rue de Rivoli, Lyon", 45.76, 4.83)


class Addresses:
    def __init__(self, error: Exception | None = None) -> None:
        self.asked: list[str] = []
        self.error = error

    async def find(self, text: str) -> list[HomePlace]:
        self.asked.append(text)
        if self.error is not None:
            raise self.error
        return [RIVOLI, OTHER]


class World:
    def __init__(self, tmp_path: Path, live: bool, error: Exception | None = None) -> None:
        self.path = tmp_path / "settings.json"
        self.settings = SettingsFile(self.path)
        self.sources = NetworkSources(self.settings)
        self.sources.set(TRANSIT_LIVE, live)
        self.addresses = Addresses(error)
        self.page = FakePage(width=1000)
        self.open()

    def open(self) -> None:
        account = Account(self.settings, MemoryPasswords(), lambda *_: FakeNextcloud([]))
        shell = Shell(
            store=InMemoryReservationStore(),
            account=account,
            options=self.settings,
            sources=self.sources,
            addresses=GatedFinder(self.addresses, lambda: self.sources.enabled(TRANSIT_LIVE)),
        )
        shell.mount(cast(ft.Page, self.page))
        asyncio.run(shell.open_preferences())

    def home(self) -> list[str]:
        return texts(tagged(self.page.dialog, "home_place"))

    def search(self, text: str) -> None:
        field = tagged(self.page.dialog, "home_place_field")
        field.value = text
        asyncio.run(field.on_submit(None))

    def answers(self) -> list[Any]:
        return [
            c
            for c in walk(self.page.dialog)
            if isinstance(c.data, dict) and "home_answer" in c.data
        ]


@pytest.fixture
def world(tmp_path: Path) -> dict[str, Any]:
    return {"tmp": tmp_path}


@given('"Live trains from Transitous" on')
def live_on(world: dict[str, Any]) -> None:
    world["w"] = World(world["tmp"], live=True)


@given('"Live trains from Transitous" off')
def live_off(world: dict[str, Any]) -> None:
    world["w"] = World(world["tmp"], live=False)


@when(parsers.parse('the user types "{text}" under Home place and picks the first answer'))
def pick_first(world: dict[str, Any], text: str) -> None:
    w: World = world["w"]
    w.search(text)
    assert w.addresses.asked == [text]
    click(w.answers()[0])


@then("Preferences show that address as the home place, and it is kept after a restart")
def shown_and_kept(world: dict[str, Any]) -> None:
    w: World = world["w"]
    assert RIVOLI.name in w.home()
    assert SettingsFile(w.path).home_place() == RIVOLI
    w.page = FakePage(width=1000)
    w.open()
    assert RIVOLI.name in w.home()


@when("the user opens Preferences \u203a Home")
def opens_home(world: dict[str, Any]) -> None:
    pass  # Preferences are open


@then("the Home place row says it needs Transitous, and no address is searched")
def needs_transitous(world: dict[str, Any]) -> None:
    w: World = world["w"]
    assert any("Live trains from Transitous" in t for t in w.home())
    assert [
        c for c in walk(w.page.dialog) if getattr(c, "data", None) == {"home_place_field": True}
    ] == []
    assert w.addresses.asked == []


def test_remove_clears_the_home_place(tmp_path: Path) -> None:
    w = World(tmp_path, live=True)
    w.settings.save_home_place(RIVOLI)
    w.page = FakePage(width=1000)
    w.open()
    click(tagged(w.page.dialog, "home_place_remove"))
    assert w.settings.home_place() is None
    assert tagged(w.page.dialog, "home_place_field") is not None


def test_a_set_home_place_shows_even_while_transitous_is_off(tmp_path: Path) -> None:
    w = World(tmp_path, live=False)
    w.settings.save_home_place(RIVOLI)
    w.page = FakePage(width=1000)
    w.open()
    assert RIVOLI.name in w.home()


def test_an_unreachable_transitous_is_said(tmp_path: Path) -> None:
    w = World(tmp_path, live=True, error=FinderUnreachable())
    w.search("10 rue de Rivoli")
    assert any("Transitous" in t and "answer" in t for t in w.home())
    assert w.settings.home_place() is None


def test_nothing_found_is_said(tmp_path: Path) -> None:
    w = World(tmp_path, live=True)
    w.addresses.find = lambda text: _none()  # type: ignore[method-assign]
    w.search("nowhere")
    assert any("No address found" in t for t in w.home())


async def _none() -> list[HomePlace]:
    return []


def test_the_address_typed_stays_above_its_answers(tmp_path: Path) -> None:
    w = World(tmp_path, live=True)
    w.search("10 rue de Rivoli, Paris")
    assert tagged(w.page.dialog, "home_place_field").value == "10 rue de Rivoli, Paris"
