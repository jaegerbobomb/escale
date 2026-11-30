"""S066 — the preferences say when the calendar last synced, or why it failed."""

from __future__ import annotations

import asyncio
from datetime import datetime
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.nextcloud import Problem
from escale_core.passwords import MemoryPasswords
from escale_core.settings import SettingsFile
from escale_core.sync import SyncReport
from escale_flet.preferences import SyncOutcome, sync_status
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, click, tagged, texts

scenarios("S066.feature")

AT_1405 = datetime.fromisoformat("2027-07-03T14:05:00+02:00")


class World:
    def __init__(self, folder: Path) -> None:
        self.settings = SettingsFile(folder / "settings.json")
        self.server = FakeNextcloud(["Personal"])
        self.account = Account(self.settings, MemoryPasswords(True), lambda *_: self.server)
        self.failure: Exception | None = None
        self.report = SyncReport()
        self.now = AT_1405
        self.page = FakePage(width=1000)

    async def sync(self) -> SyncReport:
        if self.failure is not None:
            raise self.failure
        return self.report

    def open(self) -> None:
        self.shell = Shell(account=self.account, sync=self.sync, clock=lambda: self.now)
        self.shell.mount(cast(ft.Page, self.page))
        assert self.page.appbar is not None
        menu = tagged(self.page.appbar.actions, "primary_menu")
        [preferences] = [i for i in menu.items if i.content.value == "Preferences"]
        click(preferences)

    def shown(self) -> list[str]:
        return texts(self.page.dialog)


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


@given("a connected account with a chosen calendar")
def connected(world: World) -> None:
    assert asyncio.run(world.account.connect("cloud.example.org", "jane", "pw"))
    asyncio.run(world.account.choose(world.account.calendars[0]))
    world.open()


@when("a sync ends without a problem at 14:05")
def worked(world: World) -> None:
    asyncio.run(world.shell.synchronise())


@when("a sync fails at 14:05 because of an unexpected error")
def failed(world: World) -> None:
    world.failure = ValueError("bad TZID")
    asyncio.run(world.shell.synchronise())  # does not raise


@then('the preferences say "Last synced today at 14:05"')
def last_synced(world: World) -> None:
    assert "Last synced today at 14:05" in world.shown()


@then("the preferences say the sync failed at 14:05, with the error's type and message")
def failure_shown(world: World) -> None:
    assert any(
        "Sync failed today at 14:05" in t and "ValueError: bad TZID" in t for t in world.shown()
    ), world.shown()


# --- details ---


def test_before_the_first_run(world: World) -> None:
    connected(world)
    assert "Not synced yet" in world.shown()


def test_a_server_problem_is_named(world: World) -> None:
    connected(world)
    world.report = SyncReport(problem=Problem.UNREACHABLE)
    asyncio.run(world.shell.synchronise())
    assert any(Problem.UNREACHABLE.value in t for t in world.shown())


def test_without_a_calendar_nothing_is_recorded(world: World) -> None:
    world.open()
    asyncio.run(world.shell.synchronise())
    assert world.shell.last_sync is None


def test_the_wording() -> None:
    now = AT_1405
    yesterday = datetime.fromisoformat("2027-07-02T22:10:00+02:00")
    assert sync_status(None, now) == "Not synced yet"
    assert sync_status(SyncOutcome(now, None), now) == "Last synced today at 14:05"
    assert sync_status(SyncOutcome(yesterday, None), now) == "Last synced on Fri 2 Jul at 22:10"
    failed: Any = SyncOutcome(now, "Server unreachable")
    assert sync_status(failed, now) == "Sync failed today at 14:05: Server unreachable"


def test_a_refused_change_is_named(world: World) -> None:
    connected(world)
    world.report = SyncReport(
        problem=Problem.REFUSED_CHANGE, detail="PUT ticket.pdf: 400 Bad Request"
    )
    asyncio.run(world.shell.synchronise())
    assert any(
        "The server refused a change. (PUT ticket.pdf: 400 Bad Request)" in t for t in world.shown()
    ), world.shown()
