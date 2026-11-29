"""S065 — the preference "Reminders in the calendar"."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any, cast

import flet as ft

from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.passwords import MemoryPasswords
from escale_core.settings import REMINDERS, NetworkSources, SettingsFile
from escale_core.store import InMemoryReservationStore
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, texts, walk


def test_the_reminders_switch_is_on_by_default_and_saved(tmp_path: Path) -> None:
    settings = SettingsFile(tmp_path / "settings.json")
    page = FakePage(width=1000)
    account = Account(settings, MemoryPasswords(), lambda *_: FakeNextcloud([]))
    shell = Shell(
        store=InMemoryReservationStore(),
        account=account,
        sources=NetworkSources(settings),
        options=settings,
    )
    shell.mount(cast(ft.Page, page))
    asyncio.run(shell.open_preferences())
    switch: Any = next(
        c for c in walk(page.dialog) if isinstance(c, ft.Switch) and c.data == REMINDERS
    )
    assert switch.value is True
    assert "Reminders in the calendar" in texts(page.dialog)
    switch.value = False
    switch.on_change(None)
    assert settings.option(REMINDERS, True) is False
