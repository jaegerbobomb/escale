"""S028 — the confirmation of a KDE Itinerary export says what comes and what does not."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import cast

import flet as ft

from escale_core.adapters.fake_extractor import FakeExtractor
from escale_core.importer import Importer
from escale_core.itinerary_file import read_itinerary
from escale_core.store import InMemoryReservationStore
from escale_flet.demo import demo_export
from escale_flet.import_sheet import confirmation_sheet
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, texts, walk


def test_documents_and_what_is_left_out_are_said(tmp_path: Path) -> None:
    result = read_itinerary(demo_export(tmp_path / "e.itinerary"))
    sheet = confirmation_sheet(result, lambda _: None, lambda _: None)
    shown = texts(sheet)
    assert "2 reservations found" in shown
    assert "With 2 documents." in shown
    assert "Not imported: 1 pass, settings." in shown


def test_many_reservations_scroll(tmp_path: Path) -> None:
    result = read_itinerary(demo_export(tmp_path / "e.itinerary"))
    many = type(result)(None, result.reservations * 3)
    sheet = confirmation_sheet(many, lambda _: None, lambda _: None)
    [body] = [c for c in walk(sheet) if isinstance(c.data, dict) and "sheet_body" in c.data]
    assert isinstance(body, ft.Column) and body.scroll == ft.ScrollMode.AUTO


def _phone_import(tmp_path: Path, picked: Path) -> FakePage:
    page = FakePage(width=400, platform=ft.PagePlatform.ANDROID)
    store = InMemoryReservationStore()

    async def choose_file() -> Path | None:
        return picked

    shell = Shell(importer=Importer(FakeExtractor([]), store), choose_file=choose_file)
    shell.mount(cast(ft.Page, page))
    asyncio.run(shell.start_import())
    return page


def test_on_a_phone_an_itinerary_file_is_imported(tmp_path: Path) -> None:
    # S028 reads the archive with zipfile, "so it also works on Android": seen on the
    # first APK (S013), the phone refused every import instead
    page = _phone_import(tmp_path, demo_export(tmp_path / "e.itinerary"))
    assert "2 reservations found" in texts(page.dialog)


def test_on_a_phone_a_ticket_is_still_for_the_computer(tmp_path: Path) -> None:
    ticket = tmp_path / "t.pdf"
    ticket.write_bytes(b"%PDF-1.4")
    page = _phone_import(tmp_path, ticket)
    assert "Import on your computer" in texts(page.dialog)
