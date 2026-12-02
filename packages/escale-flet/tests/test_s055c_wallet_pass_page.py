"""S055c — a museum's pass, imported as a .pkpass, in Passes & programs."""

from __future__ import annotations

import asyncio
import json
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any, cast

import flet as ft
from pytest_bdd import given, scenarios, then, when

from escale_core.account import Account
from escale_core.adapters.fake_extractor import FakeExtractor
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.importer import Importer
from escale_core.passes import PassBook
from escale_core.passwords import MemoryPasswords
from escale_core.settings import SettingsFile
from escale_core.store import InMemoryReservationStore
from escale_core.tickets import Barcode
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, click, tagged, texts, walk

scenarios("S055c.feature")

MUSEUM = {
    "passTypeIdentifier": "pass.org.example.museum",
    "serialNumber": "M-2026-0042",
    "organizationName": "Example Museum",
    "description": "Annual pass",
    "expirationDate": "2027-06-30T23:59:59+02:00",
    "barcodes": [{"format": "PKBarcodeFormatQR", "message": "MUSEUM-0042"}],
}


class World:
    def __init__(self, folder: Path) -> None:
        self.page = FakePage(width=1000, platform=ft.PagePlatform.LINUX)
        self.book = PassBook(folder / "data")
        store = InMemoryReservationStore()
        account = Account(
            SettingsFile(folder / "s.json"), MemoryPasswords(), lambda *_: FakeNextcloud()
        )
        self.shell = Shell(
            importer=Importer(FakeExtractor([]), store, self.book),  # the extractor sees no trip
            store=store,
            account=account,
            clock=lambda: datetime.fromisoformat("2026-12-02T10:00:00+01:00"),
        )
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())
        self.file = folder / "museum.pkpass"
        with zipfile.ZipFile(self.file, "w") as z:
            z.writestr("pass.json", json.dumps(MUSEUM))


@given("a museum's annual pass as a `.pkpass`", target_fixture="world")
def museum(tmp_path: Path) -> World:
    return World(tmp_path)


@when("the user imports it")
def imports(world: World) -> None:
    asyncio.run(world.shell.open_file(world.file))
    sheet = world.page.dialog
    assert "Card found" in texts(sheet) and "Annual pass" in texts(sheet)
    [add] = [c for c in walk(sheet) if isinstance(c, ft.FilledButton)]
    click(add)


@then("it is listed in Passes & programs with its barcode")
def listed(world: World) -> None:
    assert world.page.appbar is not None
    menu = tagged(world.page.appbar.actions, "primary_menu")
    click(next(i for i in menu.items if i.content.value == "Passes & programs"))
    rows: list[Any] = [
        c for c in walk(world.page.dialog) if isinstance(c.data, dict) and "pass" in c.data
    ]
    [row] = rows
    assert any("Example Museum" in t for t in texts(row))
    assert any("Annual pass" in t and "Valid until 30 Jun 2027" in t for t in texts(row))
    click(next(c for c in walk(row) if isinstance(c, ft.ListTile)))
    [box] = [c for c in walk(world.page.dialog) if isinstance(c.data, dict) and "barcode" in c.data]
    assert box.data["barcode"] == Barcode("qr", b"MUSEUM-0042")
