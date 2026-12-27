"""S094b — the translation template and the compiled catalogues are up to date."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import catalogue


def test_the_template_and_catalogues_are_up_to_date() -> None:
    assert catalogue.main("check") == 0, "run: uv run python tools/catalogue.py extract"


def test_the_template_lists_the_core_s_texts() -> None:
    template = catalogue.template().decode()
    assert 'msgid "The server cannot be reached."' in template
    assert 'msgid "Your train"' in template


def test_the_apk_keeps_babel_s_data_for_every_catalogue_language() -> None:
    """S094c: the Android build deletes Babel's data but for the shipped languages."""
    import fnmatch
    import tomllib

    from escale_core import i18n

    root = Path(__file__).resolve().parents[1]
    android = tomllib.loads((root / "packaging/android/pyproject.toml").read_text())
    globs = android["tool"]["flet"]["android"]["cleanup"]["package_files"]
    needed = ["root", "en", "en_001", "en_GB", *i18n.languages()]
    deleted = [
        name
        for name in needed
        if any(fnmatch.fnmatchcase(f"babel/locale-data/{name}.dat", g) for g in globs)
    ]
    assert deleted == []
