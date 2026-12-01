"""S055a — Passes & programs: rail cards with their barcode and validity."""

from __future__ import annotations

import asyncio
import json
import zipfile
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path
from typing import Any, cast

import flet as ft
from pytest_bdd import given, scenarios, then, when

from escale_core.account import Account
from escale_core.adapters.fake_extractor import FakeExtractor
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.importer import Importer
from escale_core.passes import PassBook, pass_from_jsonld
from escale_core.passwords import MemoryPasswords
from escale_core.settings import SettingsFile
from escale_core.store import InMemoryReservationStore
from escale_core.tickets import Barcode
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, click, tagged, texts, walk

scenarios("S055a.feature")

NOW = datetime.fromisoformat("2026-12-01T10:00:00+01:00")


def card(name: str, number: str, until: str, token: str | None = None) -> dict[str, Any]:
    element: dict[str, Any] = {
        "@type": "ProgramMembership",
        "programName": name,
        "membershipNumber": number,
        "member": {"@type": "Person", "name": "Jane Doe"},
        "validUntil": until,
    }
    if token:
        element["token"] = token
    return element


RAIL_CARD = card(
    "Carte Avantage Jeune",
    "29090100112345678",
    "2027-03-14T23:59:59+01:00",
    "qrCode:CAJ-29090100112345678",
)
OLD_CARD = card("Railcard 16-25", "RC123", "2025-06-30T23:59:59+02:00")


class World:
    def __init__(
        self, folder: Path, elements: Sequence[dict[str, Any]] = (), phone: bool = False
    ) -> None:
        platform = ft.PagePlatform.ANDROID if phone else ft.PagePlatform.LINUX
        self.page = FakePage(width=1000, platform=platform)
        self.book = PassBook(folder)
        self.extractor = FakeExtractor(list(elements))
        self.folder = folder
        self.export = folder / "kde.itinerary"
        account = Account(
            SettingsFile(folder / "s.json"), MemoryPasswords(), lambda *_: FakeNextcloud()
        )
        store = InMemoryReservationStore()
        self.shell = Shell(
            importer=Importer(self.extractor, store, self.book),
            store=store,
            account=account,
            clock=lambda: NOW,
        )
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())

    def menu(self, entry: str) -> None:
        assert self.page.appbar is not None
        menu = tagged(self.page.appbar.actions, "primary_menu")
        [item] = [i for i in menu.items if i.content.value == entry]
        click(item)

    def import_file(self, path: Path) -> None:
        asyncio.run(self.shell.open_file(path))
        sheet = self.page.dialog
        [add] = [c for c in walk(sheet) if isinstance(c, ft.FilledButton)]
        click(add)

    def rows(self) -> list[Any]:
        return [c for c in walk(self.page.dialog) if isinstance(c.data, dict) and "pass" in c.data]


@given("an imported rail card valid until 2027", target_fixture="world")
def imported(tmp_path: Path) -> World:
    world = World(tmp_path, [RAIL_CARD])
    ticket = tmp_path / "carte.pdf"
    ticket.write_bytes(b"%PDF-1.7\n")
    world.import_file(ticket)
    return world


@given("a rail card that expired in 2025", target_fixture="world")
def expired(tmp_path: Path) -> World:
    world = World(tmp_path)
    world.book.add(pass_from_jsonld(RAIL_CARD))  # type: ignore[arg-type]
    world.book.add(pass_from_jsonld(OLD_CARD))  # type: ignore[arg-type]
    return world


@given("an `.itinerary` file with a program membership", target_fixture="world")
def export(tmp_path: Path) -> World:
    world = World(tmp_path)
    with zipfile.ZipFile(world.export, "w") as z:
        z.writestr("custom/org.kde.itinerary/programs/4c1d-77", json.dumps(RAIL_CARD))
    return world


@when("the user imports it")
def imports(world: World) -> None:
    world.import_file(world.export)


@then("the page lists it with its barcode and expiry date")
def listed(world: World) -> None:
    world.menu("Passes & programs")
    [row] = world.rows()
    assert any("Valid until 14 Mar 2027" in t for t in texts(row))
    click(next(c for c in walk(row) if isinstance(c, ft.ListTile)))
    [box] = [c for c in walk(world.page.dialog) if isinstance(c.data, dict) and "barcode" in c.data]
    assert box.data["barcode"] == Barcode("qr", b"CAJ-29090100112345678")
    assert "29090100112345678" in texts(world.page.dialog)


@then('the page shows it dimmed with "Expired on" and its date, after the valid ones')
def dimmed(world: World) -> None:
    world.menu("Passes & programs")
    valid, old = world.rows()
    assert valid.data["expired"] is False and old.data["expired"] is True
    assert old.opacity < 1
    assert any("Expired on 30 Jun 2025" in t for t in texts(old))


@then("the card is in Passes & programs with the id it had in KDE Itinerary")
def kept_id(world: World) -> None:
    [found] = world.book.all()
    assert found.id == "4c1d-77"
    world.menu("Passes & programs")
    assert [r.data["pass"] for r in world.rows()] == ["4c1d-77"]


# --- details ---


def test_the_import_sheet_shows_the_card(tmp_path: Path) -> None:
    world = World(tmp_path, [RAIL_CARD])
    ticket = tmp_path / "carte.pdf"
    ticket.write_bytes(b"%PDF-1.7\n")
    asyncio.run(world.shell.open_file(ticket))
    shown = texts(world.page.dialog)
    assert "Card found" in shown and "Passes & programs" in shown and "Add" in shown
    assert world.book.all() == []  # nothing before "Add"


def test_empty_page_says_how_to_add(tmp_path: Path) -> None:
    world = World(tmp_path)
    world.menu("Passes & programs")
    assert "No passes yet" in texts(world.page.dialog)


def test_a_card_is_removed_after_confirmation(tmp_path: Path) -> None:
    world = World(tmp_path)
    world.book.add(pass_from_jsonld(RAIL_CARD))  # type: ignore[arg-type]
    world.menu("Passes & programs")
    [row] = world.rows()
    click(next(c for c in walk(row) if isinstance(c, ft.ListTile)))

    def button(label: str) -> Any:
        return next(
            c
            for c in walk(world.page.dialog)
            if isinstance(c, (ft.TextButton, ft.FilledButton)) and label in texts(c)
        )

    click(button("Remove this card…"))
    assert len(world.book.all()) == 1  # asks first
    click(button("Remove"))
    assert world.book.all() == []
    assert "No passes yet" in texts(world.page.dialog)


def test_on_a_phone_the_page_is_a_sheet(tmp_path: Path) -> None:
    world = World(tmp_path, phone=True)
    world.page.width = 380
    world.shell.resize(380)
    world.menu("Passes & programs")
    assert isinstance(world.page.dialog, ft.BottomSheet)
