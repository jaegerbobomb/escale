"""S099 — the phone's build without the desktop's password store (ADR-0018)."""

from __future__ import annotations

import io
import subprocess
import sys
import tomllib
import zipfile
from pathlib import Path

from packaging.requirements import Requirement

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import apk_contents

ROOT = Path(__file__).resolve().parents[1]
PHONE = {"platform_system": "Android", "sys_platform": "linux"}
"""How `flet build` installs a phone's packages: Linux's ``sys_platform``, but Android's
``platform_system`` (urllib3-future's qh3 marker leaves qh3 out of the APK this way)."""
DESKTOP = {"platform_system": "Linux", "sys_platform": "linux"}


def wanted(env: dict[str, str]) -> set[str]:
    project = tomllib.loads((ROOT / "packages/escale-core/pyproject.toml").read_text())
    found = set()
    for line in project["project"]["dependencies"]:
        r = Requirement(line)
        if r.marker is None or r.marker.evaluate(env):
            found.add(r.name)
    return found


def test_no_keyring_nor_jeepney_on_a_phone() -> None:
    assert {"keyring", "jeepney"} <= wanted(DESKTOP)
    assert not {"keyring", "jeepney"} & wanted(PHONE)


def test_the_app_starts_without_keyring() -> None:
    """``keyring`` blocked: the app module still imports, and a phone's passwords go to
    the secure storage."""
    code = (
        "import sys; sys.modules['keyring'] = None\n"
        "import flet as ft\n"
        "from escale_flet import app\n"
        "page = type('P', (), {'platform': ft.PagePlatform.ANDROID, 'web': False})()\n"
        "print(type(app.passwords_for(page, lambda: object())).__name__)\n"
    )
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == "SecurePasswords"


def apk(*dists: str) -> bytes:
    inner = io.BytesIO()
    with zipfile.ZipFile(inner, "w") as z:
        for d in dists:
            z.writestr(f"{d}.dist-info/METADATA", "Name: x")
    outer = io.BytesIO()
    with zipfile.ZipFile(outer, "w") as z:
        z.writestr("assets/sitepackages.zip", inner.getvalue())
    return outer.getvalue()


def test_the_apk_s_packages_are_listed_and_checked(tmp_path: Path) -> None:
    good = tmp_path / "good.apk"
    good.write_bytes(apk("flet-1.2.0", "caldav-3.7.0"))
    assert apk_contents.packages(good) == {"flet", "caldav"}
    assert apk_contents.main([str(good), "--without", "keyring", "cryptography"]) == 0
    bad = tmp_path / "bad.apk"
    bad.write_bytes(apk("keyring-25.7.0", "jaraco.classes-3.4.0"))
    assert apk_contents.packages(bad) == {"keyring", "jaraco-classes"}
    assert apk_contents.main([str(bad), "--without", "keyring", "cryptography"]) == 1
