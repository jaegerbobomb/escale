"""S094d — translations made on Weblate: a pull request that changes only a `.po` is
read as it is, and a translation that would break Escale is caught."""

from __future__ import annotations

import shutil
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import catalogue

from escale_core import i18n

ROOT = Path(__file__).resolve().parents[1]
WEBLATE = "https://hosted.weblate.org/projects/escale"


@pytest.fixture
def locales(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    copy = tmp_path / "locale"
    shutil.copytree(catalogue.LOCALES, copy)
    monkeypatch.setattr(i18n, "LOCALES", copy)
    monkeypatch.setattr(catalogue, "LOCALES", copy)
    yield copy
    i18n.use(None)


def test_a_po_changed_alone_is_read_as_it_is(locales: Path) -> None:
    po = locales / "fr" / "LC_MESSAGES" / "escale.po"
    text = po.read_text()
    assert 'msgstr "Mes voyages"' in text
    po.write_text(text.replace('msgstr "Mes voyages"', 'msgstr "Mes trajets"'))
    i18n.use("fr")
    assert i18n.tr("My trips") == "Mes trajets"
    assert catalogue.problems() == []


def test_no_compiled_catalogue_in_the_repository() -> None:
    assert list(catalogue.LOCALES.glob("**/*.mo")) == []


def test_a_new_language_from_weblate_is_offered(locales: Path) -> None:
    (locales / "de" / "LC_MESSAGES").mkdir(parents=True)
    shutil.copy(catalogue.TEMPLATE, locales / "de" / "LC_MESSAGES" / "escale.po")
    assert "de" in i18n.languages()


def test_a_translation_that_would_break_a_placeholder_is_caught(locales: Path) -> None:
    po = locales / "fr" / "LC_MESSAGES" / "escale.po"
    text = po.read_text()
    assert 'msgstr "Supprimer {name} ?"' in text
    po.write_text(text.replace('msgstr "Supprimer {name} ?"', 'msgstr "Supprimer {nom} ?"'))
    [problem] = catalogue.problems()
    assert "{nom}" in problem and "Delete {name}?" in problem


def test_the_readme_says_how_to_help_translate() -> None:
    readme = (ROOT / "README.md").read_text()
    assert WEBLATE in readme
    how_to = (ROOT / "docs/how-to/use-escale-in-your-language.md").read_text()
    assert WEBLATE in how_to
