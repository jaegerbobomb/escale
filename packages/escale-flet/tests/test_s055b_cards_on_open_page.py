"""S055b — a sync run that brings a card shows it on the open Passes & programs page."""

from __future__ import annotations

import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import cast

import flet as ft

from escale_core.account import Account
from escale_core.adapters.fake_extractor import FakeExtractor
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.importer import Importer
from escale_core.pass_sync import FOLDER
from escale_core.passes import PassBook
from escale_core.passwords import MemoryPasswords
from escale_core.settings import SettingsFile
from escale_core.store import InMemoryReservationStore
from escale_core.sync import Sync
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, click, tagged, texts, walk

RAIL_CARD = {
    "@type": "ProgramMembership",
    "programName": "Carte Avantage Jeune",
    "membershipNumber": "29090100112345678",
    "validUntil": "2027-03-14T23:59:59+01:00",
}


def test_cards_from_another_device_appear_on_the_open_page(tmp_path: Path) -> None:
    server = FakeNextcloud(["Trips"])
    account = Account(SettingsFile(tmp_path / "s.json"), MemoryPasswords(), lambda *_: server)
    asyncio.run(account.connect("cloud.test", "jane", "pw"))
    asyncio.run(account.choose(account.calendars[0]))
    store, book = InMemoryReservationStore(), PassBook(tmp_path)
    page = FakePage(width=1000, platform=ft.PagePlatform.LINUX)
    shell = Shell(
        importer=Importer(FakeExtractor([]), store, book),
        store=store,
        account=account,
        sync=Sync(store, account, passes=book).run,
        clock=lambda: datetime.fromisoformat("2026-12-01T10:00:00+01:00"),
    )
    shell.mount(cast(ft.Page, page))
    asyncio.run(shell.refresh())
    assert page.appbar is not None
    menu = tagged(page.appbar.actions, "primary_menu")
    click(next(i for i in menu.items if i.content.value == "Passes & programs"))
    assert "No passes yet" in texts(page.dialog)

    server.files[f"{FOLDER}/4c1d-77.json"] = json.dumps(RAIL_CARD).encode()
    asyncio.run(shell.synchronise())

    rows = [c for c in walk(page.dialog) if isinstance(c.data, dict) and "pass" in c.data]
    assert [r.data["pass"] for r in rows] == ["4c1d-77"]
