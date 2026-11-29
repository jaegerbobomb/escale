"""S070 — About Escale: version (and test build), licence, links to the project."""

from __future__ import annotations

import asyncio
from importlib.metadata import version
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.passwords import MemoryPasswords
from escale_core.settings import SettingsFile
from escale_flet.about import ISSUES, PROJECT
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, click, tagged, texts, walk

scenarios("S070.feature")

VERSION = version("escale-flet")


class World:
    def __init__(self, folder: Path, width: float = 1000) -> None:
        self.page = FakePage(width=width)
        self.opened: list[str] = []
        account = Account(
            SettingsFile(folder / "s.json"), MemoryPasswords(), lambda *_: FakeNextcloud()
        )
        self.shell = Shell(account=account, launch=self.launch)
        self.shell.mount(cast(ft.Page, self.page))

    async def launch(self, url: str) -> None:
        self.opened.append(url)

    def about(self) -> Any:
        assert self.page.appbar is not None
        menu = tagged(self.page.appbar.actions, "primary_menu")
        assert menu.items[-1].content.value == "About Escale"  # last, as in the HIG
        click(menu.items[-1])
        return self.page.dialog


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


@given("a test APK built from commit fe21498 by CI build 135")
def test_apk(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ESCALE_BUILD", "fe21498, build 135")


@given("the About window")
def about_window(world: World) -> None:
    world.about()


@when('the user opens "About Escale" from the main menu')
def opens(world: World) -> None:
    world.about()


@when('the user taps "Project on GitHub"')
def taps_project(world: World) -> None:
    [row] = [c for c in walk(world.page.dialog) if getattr(c, "data", None) == {"link": PROJECT}]
    click(row)


@then('the window says "Version 0.42.0 (fe21498, build 135)"')
def says_build(world: World) -> None:
    assert f"Version {VERSION} (fe21498, build 135)" in texts(world.page.dialog)


@then("https://github.com/jaegerbobomb/escale opens in the browser")
def project_opened(world: World) -> None:
    assert world.opened == ["https://github.com/jaegerbobomb/escale"]


# --- details ---


def test_name_licence_and_both_links(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ESCALE_BUILD", raising=False)
    shown = texts(world.about())
    assert "Escale" in shown and f"Version {VERSION}" in shown
    assert any("GPL-3.0-or-later" in t for t in shown), shown
    assert "Project on GitHub" in shown and "Report an issue" in shown
    assert ISSUES == PROJECT + "/issues"


def test_on_a_phone_it_is_a_sheet(tmp_path: Path) -> None:
    world = World(tmp_path, width=400)
    assert isinstance(world.about(), ft.BottomSheet)


def test_the_preferences_no_longer_end_with_the_version(world: World) -> None:
    assert world.page.appbar is not None
    menu = tagged(world.page.appbar.actions, "primary_menu")
    [prefs] = [i for i in menu.items if i.content.value == "Preferences"]
    click(prefs)
    assert not [t for t in texts(world.page.dialog) if VERSION in t]


def test_closing(world: World) -> None:
    world.about()
    click(tagged(world.page.dialog, "close", True))
    asyncio.run(asyncio.sleep(0))
    assert world.page.dialog is None or not world.page.dialog.open


def test_it_follows_the_window_across_450_px(world: World) -> None:
    world.about()
    world.page.resize(400)
    assert isinstance(world.page.dialog, ft.BottomSheet)
    assert len(world.page.dialogs) == 1
