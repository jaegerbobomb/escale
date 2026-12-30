"""S059 — the first launch: a welcome page, then never again."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import cast

import flet as ft
from pytest_bdd import given, scenarios, then, when

from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.importer import reservation_from_jsonld
from escale_core.passwords import MemoryPasswords
from escale_core.settings import NetworkSources, SettingsFile
from escale_core.store import InMemoryReservationStore
from escale_flet.demo import LONDON_TRIP
from escale_flet.shell import WELCOMED, Shell
from escale_flet.testing import FakePage, click, tagged, walk

scenarios("S059.feature")


class World:
    def __init__(self, folder: Path, welcomed: bool = False, trips: bool = False) -> None:
        self.settings = SettingsFile(folder / "settings.json")
        if welcomed:
            self.settings.save_option(WELCOMED, True)
        self.store = InMemoryReservationStore()
        if trips:
            found = [reservation_from_jsonld(e, ()) for e in LONDON_TRIP]
            asyncio.run(self.store.add(None, [r for r in found if r]))
        account = Account(self.settings, MemoryPasswords(), lambda *_: FakeNextcloud())
        self.shell = Shell(
            store=self.store,
            account=account,
            sources=NetworkSources(self.settings),
            options=self.settings,
        )
        self.page = FakePage(width=1000)
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())

    def welcome(self) -> ft.Control | None:
        found = [
            c for c in walk(self.shell.body) if isinstance(c.data, dict) and c.data.get("welcome")
        ]
        return found[0] if found else None

    def button(self, label: str) -> ft.Control:
        [found] = [
            c
            for c in walk(self.shell.body)
            if isinstance(c, ft.FilledButton | ft.OutlinedButton | ft.TextButton)
            and c.content == label
        ]
        return found


@given("a first launch", target_fixture="world")
def first_launch(tmp_path: Path) -> World:
    world = World(tmp_path)
    assert world.welcome() is not None
    return world


@given("a device already welcomed", target_fixture="world")
def welcomed(tmp_path: Path) -> World:
    return World(tmp_path, welcomed=True)


@when('the user chooses "Use Without Sync"')
def skip(world: World) -> None:
    click(world.button("Use Without Sync"))


@when('the user chooses "Connect Nextcloud…"')
def connect(world: World) -> None:
    click(world.button("Connect Nextcloud…"))


@when("Escale starts again without an account or a trip")
def again(world: World) -> None:
    asyncio.run(world.shell.refresh())


@then("the empty timeline is shown and Preferences › Account stays available")  # noqa: RUF001
def empty_timeline(world: World) -> None:
    assert world.welcome() is None
    assert world.settings.option(WELCOMED, False)
    assert world.page.appbar is not None
    menu = tagged(world.page.appbar.actions, "primary_menu")
    assert "Preferences" in [i.content.value for i in menu.items]


@then("Preferences opens on the account")
def preferences_open(world: World) -> None:
    assert world.shell.preferences is not None
    assert world.welcome() is None


@then("the empty timeline is shown, not the welcome page")
def not_twice(world: World) -> None:
    assert world.welcome() is None


# --- details ---


def test_an_install_with_trips_is_not_welcomed(tmp_path: Path) -> None:
    assert World(tmp_path, trips=True).welcome() is None


def test_the_page_offers_the_online_services_off(tmp_path: Path) -> None:
    world = World(tmp_path)
    page = world.welcome()
    switches = [c for c in walk(page) if isinstance(c, ft.Switch)]
    assert [s.data for s in switches] == [
        "osm_places",
        "weather",
        "transit_live",
        "google_links",
        "pass_updates",  # S045a
    ]
    assert not any(s.value for s in switches)


def test_the_page_scrolls_from_the_window_s_edge(tmp_path: Path) -> None:
    """Seen on 2026-12-29: the scrollbar ran down the middle column, not the window's
    edge. What scrolls takes the whole width; the text stays 440 px wide, centred."""
    page = World(tmp_path).welcome()
    assert isinstance(page, ft.Column)
    assert page.scroll is not None and page.expand
    assert not [c for c in walk(page) if c is not page and getattr(c, "scroll", None)]
    # at most 440 px wide, narrower on a phone: a fixed 440 px was cut on a 412 px
    # screen (2026-12-30)
    assert [c.max_width for c in walk(page) if isinstance(c, ft.Container) and c.max_width] == [440]
    assert not [c for c in walk(page) if isinstance(c, ft.Container) and c.width]
