"""S094b — under a pseudo-translation, no English text is left on the main screens.

Every text of the catalogue becomes ``[text]``; what is still bare English on a screen
was not put through the catalogue. Data (names, stations, dates, numbers) stays bare.
"""

from __future__ import annotations

import asyncio
import re
import sys
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest

from escale_core import i18n
from escale_core.adapters.fake_extractor import FakeExtractor
from escale_core.extraction import Document
from escale_core.importer import Importer, reservation_from_jsonld
from escale_core.store import InMemoryReservationStore
from escale_flet.demo import LONDON_TRIP
from escale_flet.shell import Shell, Tab
from escale_flet.testing import FakePage, texts

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
import catalogue  # type: ignore[import-not-found]

DATES = {
    *[
        "Mon",
        "Tue",
        "Wed",
        "Thu",
        "Fri",
        "Sat",
        "Sun",
        "Jan",
        "Feb",
        "Mar",
        "Apr",
        "May",
        "Jun",
        "Jul",
        "Aug",
        "Sep",
        "Sept",
        "Oct",
        "Nov",
        "Dec",
    ],
    *["July", "min"],
}
"""Words Babel writes (English dates, as "xx" has no CLDR data) and units."""


def _words(value: Any) -> set[str]:
    if isinstance(value, str):
        return set(re.findall(r"[A-Za-z]{3,}", value))
    if isinstance(value, dict):
        return set().union(*(_words(v) for v in value.values())) if value else set()
    if isinstance(value, list):
        return set().union(*(_words(v) for v in value)) if value else set()
    return set()


DATA = _words(LONDON_TRIP) | {"Escale", "Nextcloud", "CalDAV", "France"}


def english(shown: list[str]) -> list[str]:
    """The texts with a word outside brackets that is not data."""
    left = []
    for text in shown:
        bare = re.sub(r"\[[^\]]*\]", "", text)
        if [w for w in re.findall(r"[A-Za-z]{3,}", bare) if w not in DATA | DATES]:
            left.append(text)
    return left


@pytest.fixture
def pseudo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setattr(i18n, "LOCALES", catalogue.pseudo(tmp_path))
    i18n.use("xx")
    yield
    i18n.use(None)


def shell(page: FakePage, extractor: Any = None) -> Shell:
    store = InMemoryReservationStore()
    found = [r for r in (reservation_from_jsonld(e, ("d",)) for e in LONDON_TRIP) if r]
    asyncio.run(store.add(Document("d", "b.pdf", "application/pdf"), found))
    now = datetime.fromisoformat(LONDON_TRIP[1]["checkinTime"])
    importer = Importer(extractor or FakeExtractor([]), store)
    s = Shell(store=store, importer=importer, clock=lambda: now)
    s.mount(cast(ft.Page, page))
    asyncio.run(s.refresh())
    return s


def test_the_tabs(pseudo: None) -> None:
    page = FakePage(width=1000)
    s = shell(page)
    shown = texts(page.controls) + texts(page.appbar)
    for tab in (Tab.TRIPS, Tab.STATISTICS):
        s.select(tab)
        shown += texts(page.controls)
    assert english(shown) == []


def test_the_preferences(pseudo: None, tmp_path: Path) -> None:
    from escale_core.account import Account
    from escale_core.passwords import MemoryPasswords
    from escale_core.settings import SettingsFile

    page = FakePage(width=1000)
    s = shell(page)
    from escale_core.adapters.fake_nextcloud import FakeNextcloud

    server = FakeNextcloud(["Personal"])
    s.account = Account(SettingsFile(tmp_path / "s.json"), MemoryPasswords(True), lambda *_: server)
    asyncio.run(s.open_preferences())
    assert english(texts(page.dialog)) == []


def test_the_import_sheet(pseudo: None, tmp_path: Path) -> None:
    page = FakePage(width=1000)
    s = shell(page, FakeExtractor([LONDON_TRIP[0]]))
    ticket = tmp_path / "ticket.pdf"
    ticket.write_bytes(b"%PDF-1.7")
    asyncio.run(s.open_file(ticket))
    assert english(texts(page.dialog)) == []


def test_without_the_pseudo_catalogue_the_texts_are_english() -> None:
    page = FakePage(width=1000)
    shell(page)
    assert english(texts(page.appbar)) != [], "the check itself sees English"
