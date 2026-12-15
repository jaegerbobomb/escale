"""S041c — a notification's small icon on Android is Escale's, drawn from its alpha.

Android draws the small icon in one colour from the image's alpha: the launcher's full
colour icon comes out as a plain disc. Escale ships a white silhouette instead, through
``tool.flet.android.res_dir`` (Flet 1.1.3 copies that directory into the app's ``res``),
and the notifications plugin is initialised with its name.
"""

from __future__ import annotations

import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).parents[3]
PACKAGING = ROOT / "packaging" / "android"
NOTIFY = ROOT / "packages/escale-flet/src/flutter/flet_escale_notify/lib/src/notify.dart"
ANDROID = "{http://schemas.android.com/apk/res/android}"


def test_the_app_ships_a_white_silhouette_as_its_notification_icon() -> None:
    settings = tomllib.loads((PACKAGING / "pyproject.toml").read_text())
    res = PACKAGING / settings["tool"]["flet"]["android"]["res_dir"]
    icon = ET.parse(res / "drawable" / "ic_stat_escale.xml").getroot()
    assert icon.tag == "vector"
    paths = icon.findall("path")
    assert paths and all(p.get(f"{ANDROID}fillColor") == "#FFFFFFFF" for p in paths)


def test_the_notifications_are_initialised_with_it() -> None:
    source = NOTIFY.read_text()
    assert 'AndroidInitializationSettings("ic_stat_escale")' in source
    assert "@mipmap/ic_launcher" not in source
