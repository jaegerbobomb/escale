"""S053 — the watched folder in Preferences (not on a phone) and its toast."""

from __future__ import annotations

import asyncio
import os
from collections.abc import Callable
from pathlib import Path
from typing import Any, cast

import flet as ft

from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.passwords import MemoryPasswords
from escale_core.settings import SettingsFile
from escale_core.store import InMemoryReservationStore
from escale_core.watched import WatchedFolder
from escale_flet.shell import WELCOMED, Shell
from escale_flet.testing import FakePage, walk


class World:
    def __init__(self, folder: Path, platform: ft.PagePlatform = ft.PagePlatform.LINUX) -> None:
        self.downloads = folder / "Downloads"
        self.downloads.mkdir()
        self.settings = SettingsFile(folder / "settings.json")
        self.settings.save_option(WELCOMED, True)
        self.opened: list[Path] = []
        account = Account(self.settings, MemoryPasswords(), lambda *_: FakeNextcloud())
        self.shell = Shell(store=InMemoryReservationStore(), account=account, options=self.settings)
        self.page = FakePage(width=1000, platform=platform)
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())

        async def opened(
            path: Path, on_imported: Callable[[], None] | None = None, result: Any = None
        ) -> None:
            self.opened.append(path)

        self.shell.open_file = opened  # type: ignore[method-assign]

    def switch(self) -> ft.Switch | None:
        asyncio.run(self.shell.open_preferences())
        found = [
            c for c in walk(self.page.dialog) if isinstance(c, ft.Switch) and c.data == "watched"
        ]
        return found[0] if found else None


def test_preferences_turn_it_on_from_now(tmp_path: Path) -> None:
    world = World(tmp_path)
    switch = world.switch()
    assert switch is not None and not switch.value
    switch.value = True
    assert switch.on_change is not None
    cast(Any, switch.on_change)(None)
    saved = world.settings.watched()
    assert saved.on and saved.since > 0


def test_not_on_a_phone(tmp_path: Path) -> None:
    assert World(tmp_path, ft.PagePlatform.ANDROID).switch() is None


def test_a_new_ticket_raises_a_toast_whose_action_imports_it(tmp_path: Path) -> None:
    world = World(tmp_path)
    world.settings.save_watched(WatchedFolder(True, str(world.downloads), 1.0))
    ticket = world.downloads / "ticket.pdf"
    ticket.write_bytes(b"%PDF-1.4")
    os.utime(ticket, (100.0, 100.0))
    asyncio.run(world.shell.watch_folder())
    asyncio.run(world.shell.watch_folder())  # its size held still
    snack = world.page.dialog
    assert isinstance(snack, ft.SnackBar)
    assert "New ticket in Downloads: ticket.pdf" in str(cast(ft.Text, snack.content).value)
    assert snack.action is not None and snack.on_action is not None
    click_action = snack.on_action
    asyncio.run(cast(Any, click_action)(None))
    assert world.opened == [ticket]
    asyncio.run(world.shell.watch_folder())
    assert world.page.dialogs.count(snack) == 1  # offered once
