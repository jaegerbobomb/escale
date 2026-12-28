"""S094b — texts go through gettext's catalogue (ADR-0017)."""

from __future__ import annotations

import io
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

import pytest
from babel.messages.catalog import Catalog
from babel.messages.pofile import write_po

from escale_core import i18n
from escale_core.nextcloud import Problem
from escale_core.reminders import name


@pytest.fixture
def pseudo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """A catalogue for "xx" that wraps a few texts in brackets."""
    catalog = Catalog(locale="de")  # two plural forms; CLDR gives French three
    catalog.add("The server cannot be reached.", "[The server cannot be reached.]")
    catalog.add("Your train", "[Your train]")
    catalog.add(("{n} pass", "{n} passes"), ("[{n} pass]", "[{n} passes]"))
    out = io.BytesIO()
    write_po(out, catalog)
    folder = tmp_path / "xx" / "LC_MESSAGES"
    folder.mkdir(parents=True)
    (folder / "escale.po").write_bytes(out.getvalue())
    monkeypatch.setattr(i18n, "LOCALES", tmp_path)
    i18n.use("xx")
    yield
    i18n.use(None)


def test_english_without_a_catalogue() -> None:
    assert i18n.tr("Your train") == "Your train"
    assert Problem.UNREACHABLE.text() == "The server cannot be reached."


def test_texts_and_plurals_come_from_the_catalogue(pseudo: None) -> None:
    assert Problem.UNREACHABLE.text() == "[The server cannot be reached.]"
    assert i18n.ngettext("{n} pass", "{n} passes", 1).format(n=1) == "[1 pass]"
    assert i18n.ngettext("{n} pass", "{n} passes", 3).format(n=3) == "[3 passes]"


def test_a_core_text_built_at_call_time_is_translated(pseudo: None) -> None:
    from escale_core.importer import reservation_from_jsonld

    train = reservation_from_jsonld({"@type": "TrainReservation", "reservationFor": {}}, ())
    assert train is not None and name(train) == "[Your train]"


def test_an_unknown_language_falls_back_to_english() -> None:
    i18n.use("zz")
    try:
        assert i18n.tr("Your train") == "Your train"
        assert i18n.day(datetime(2026, 7, 8)) == "Wed 8 Jul", "dates too"
    finally:
        i18n.use(None)
