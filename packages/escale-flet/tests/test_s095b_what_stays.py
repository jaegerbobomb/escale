"""S095b — say what stays on the device with a CalDAV calendar."""

from __future__ import annotations

from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenario, then, when

from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.nextcloud import Problem
from escale_core.passwords import MemoryPasswords
from escale_core.settings import SettingsFile
from escale_flet.preferences import STAYS_HERE
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, button, click, tagged, texts


class World:
    def __init__(self, folder: Path, nextcloud: bool) -> None:
        self.page = FakePage(width=1000)
        self.account = Account(
            SettingsFile(folder / "settings.json"),
            MemoryPasswords(lasting=True),
            lambda url, login, pw: FakeNextcloud(["Personal"], nextcloud=nextcloud),
            caldav_for=lambda url, login, pw: FakeNextcloud(["Personal"], has_files=False),
        )

    def open_preferences(self) -> Any:
        shell = Shell(account=self.account)
        shell.mount(cast(ft.Page, self.page))
        assert self.page.appbar is not None
        menu = tagged(self.page.appbar.actions, "primary_menu")
        [preferences] = [i for i in menu.items if i.content.value == "Preferences"]
        click(preferences)
        return self.page.dialog

    def connect(self) -> None:
        for name, value in (("url", "dav.example.org"), ("login", "jane"), ("password", "pw")):
            entry = tagged(self.page.dialog, "field", name)
            entry.value = value
            entry.on_change(None)
        click(button(self.page.dialog, "Connect"))


@pytest.fixture
def world(tmp_path: Path) -> dict[str, Any]:
    return {"folder": tmp_path}


@scenario("S095b.feature", "The preferences of a CalDAV account")
def test_the_preferences_of_a_caldav_account() -> None:
    pass


@given("an account on a CalDAV server")
def on_caldav(world: dict[str, Any]) -> None:
    world["w"] = World(world["folder"], nextcloud=False)


@when("the user opens the preferences")
def opens(world: dict[str, Any]) -> None:
    w: World = world["w"]
    w.open_preferences()
    w.connect()


@then("they say ticket files stay on this device")
def says_so(world: dict[str, Any]) -> None:
    w: World = world["w"]
    assert w.account.saved.kind == "caldav"
    shown = texts(w.page.dialog)
    assert STAYS_HERE in shown and "CalDAV calendar" in shown


# --- around the scenario ---


def test_the_form_asks_for_either_server(tmp_path: Path) -> None:
    w = World(tmp_path, nextcloud=True)
    dialog = w.open_preferences()
    assert "Sync account" in texts(dialog)
    assert tagged(dialog, "field", "url").label == "Server address"


def test_a_nextcloud_account_says_nothing_of_it(tmp_path: Path) -> None:
    w = World(tmp_path, nextcloud=True)
    w.open_preferences()
    w.connect()
    shown = texts(w.page.dialog)
    assert w.account.saved.kind == "nextcloud" and STAYS_HERE not in shown


def test_neither_server_says_so() -> None:
    assert Problem.NOT_NEXTCLOUD.value == "No Nextcloud or CalDAV calendar found at this address."
