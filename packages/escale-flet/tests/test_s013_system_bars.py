"""S013 — on a phone, nothing hides under the navigation bar: Android draws the app edge
to edge, and a bottom sheet only avoids the top and the sides (seen on the first APK:
the last kinds of "Add a booking" sat under the navigation bar)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import cast

import flet as ft

from escale_flet.manual_entry import kind_chooser
from escale_flet.shell import Shell
from escale_flet.testing import FakePage

SOURCES = Path(__file__).parents[1] / "src" / "escale_flet"


def clear_of_the_navigation_bar(control: object) -> bool:
    return isinstance(control, ft.SafeArea) and control.avoid_intrusions_bottom


def test_the_add_manually_sheet_ends_above_the_navigation_bar() -> None:
    sheet = kind_chooser(lambda _: None, lambda _: None, sheet=True)
    assert isinstance(sheet, ft.BottomSheet)
    assert clear_of_the_navigation_bar(sheet.content)


def test_every_bottom_sheet_ends_above_the_navigation_bar() -> None:
    for source in SOURCES.glob("*.py"):
        text = source.read_text()
        for match in re.finditer(r"ft\.BottomSheet\(\s*(\w+)\(", text):
            assert match.group(1) == "clear_of_system_bars", f"{source.name}: {match.group()}"
        bare = re.findall(r"ft\.BottomSheet\((?!\s*\w+\()", text)
        assert not bare, f"{source.name}: a bottom sheet without clear_of_system_bars"


def test_the_window_s_content_ends_above_the_navigation_bar() -> None:
    page = FakePage(width=400)
    shell = Shell()
    shell.mount(cast(ft.Page, page))
    [content] = page.controls
    assert isinstance(content, ft.SafeArea) and clear_of_the_navigation_bar(content)
    assert content.content is shell.body
