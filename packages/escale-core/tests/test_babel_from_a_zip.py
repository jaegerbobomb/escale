"""Babel read from a zip archive, as `flet build` ships the Python packages in some
builds (the F-Droid trial, S101): its CLDR data must still be found (S094a, S094c)."""

from __future__ import annotations

import subprocess
import sys
import zipfile
from pathlib import Path

import babel

import escale_core


def _zipped(archive: Path, *packages: Path) -> Path:
    with zipfile.ZipFile(archive, "w") as z:
        for package in packages:
            for f in package.rglob("*"):
                if f.is_file() and "__pycache__" not in f.parts:
                    z.write(f, f.relative_to(package.parent))
    return archive


def _run(archive: Path, code: str) -> str:
    head = (
        f"import sys; sys.path.insert(0, {str(archive)!r})\n"
        "import babel; assert babel.__file__.startswith(sys.path[0]), babel.__file__\n"
    )
    out = subprocess.run([sys.executable, "-c", head + code], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr[-2000:]
    return out.stdout.strip()


def test_dates_are_written_with_babel_inside_a_zip(tmp_path: Path) -> None:
    archive = _zipped(tmp_path / "sitepackages.zip", Path(babel.__file__).parent)
    code = (
        "from datetime import date\n"
        "from escale_core import i18n\n"
        "i18n.use('fr')\n"
        "print(i18n.date_range(date(2026, 7, 8), date(2026, 7, 10)))\n"
    )
    assert _run(archive, code) == "8–10 juil. 2026"


def test_escale_speaks_french_from_inside_a_zip(tmp_path: Path) -> None:
    """Tried on a phone (2026-12-28): the app stayed in English, its catalogues being
    looked for as plain files inside ``sitepackages.zip`` (S094c)."""
    archive = _zipped(
        tmp_path / "sitepackages.zip",
        Path(babel.__file__).parent,
        Path(escale_core.__file__).parent,
    )
    code = (
        "import escale_core; assert escale_core.__file__.startswith(sys.path[0])\n"
        "from escale_core import i18n\n"
        "print(i18n.languages(), i18n.pick(['fr_FR']))\n"
        "i18n.use(i18n.pick(['fr_FR']))\n"
        "print(i18n.tr('Preferences'))\n"
    )
    assert _run(archive, code).splitlines() == ["['en', 'fr'] fr", "Préférences"]


def test_a_copy_missing_files_is_made_again(tmp_path: Path) -> None:
    """Seen on a phone (2026-12-30): "unknown locale 'de'" on the statistics, French
    working: a copy beside the archive that lacked some of Babel's files was taken for
    whole, its marker there. A copy without all the archive's files is made again."""
    archive = _zipped(
        tmp_path / "sitepackages.zip",
        Path(babel.__file__).parent,
        Path(escale_core.__file__).parent,
    )
    first = "from escale_core import i18n\nprint(i18n.LANGUAGE)\n"
    _run(archive, first)  # the copy
    [copy] = list(tmp_path.glob("babel-data-*"))
    (copy / "locale-data" / "de.dat").unlink()  # as found on the phone
    code = "from escale_core.countries import country_code\nprint(country_code('Deutschland'))\n"
    assert _run(archive, code) == "DE"
