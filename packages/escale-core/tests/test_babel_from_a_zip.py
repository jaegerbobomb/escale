"""Babel read from a zip archive, as `flet build` ships the Python packages in some
builds (the F-Droid trial, S101): its CLDR data must still be found (S094a, S094c)."""

from __future__ import annotations

import subprocess
import sys
import zipfile
from pathlib import Path

import babel


def test_dates_are_written_with_babel_inside_a_zip(tmp_path: Path) -> None:
    archive = tmp_path / "sitepackages.zip"
    package = Path(babel.__file__).parent
    with zipfile.ZipFile(archive, "w") as z:
        for f in package.rglob("*"):
            if f.is_file() and "__pycache__" not in f.parts:
                z.write(f, f.relative_to(package.parent))
    code = (
        f"import sys; sys.path.insert(0, {str(archive)!r})\n"
        "import babel; assert babel.__file__.startswith(sys.path[0]), babel.__file__\n"
        "from datetime import date\n"
        "from escale_core import i18n\n"
        "i18n.use('fr')\n"
        "print(i18n.date_range(date(2026, 7, 8), date(2026, 7, 10)))\n"
    )
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr[-2000:]
    assert out.stdout.strip() == "8–10 juil. 2026"
