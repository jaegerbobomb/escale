"""Generate the stories' `.feature` files before the tests are collected.

They are build artifacts (gitignored), so a fresh clone gets them on its first
`uv run pytest`.
"""

import locale
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parent


def pytest_configure() -> None:
    subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "extract_features.py"),
            "--output-dir=tests/features",
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )


@pytest.fixture(autouse=True)
def _no_device_region(monkeypatch: pytest.MonkeyPatch) -> None:
    """No home country guessed from the machine running the tests (S087): a test that
    needs one sets it."""
    monkeypatch.delenv("LC_ALL", raising=False)
    monkeypatch.delenv("LANG", raising=False)
    monkeypatch.setattr(locale, "getlocale", lambda *_: (None, None))
