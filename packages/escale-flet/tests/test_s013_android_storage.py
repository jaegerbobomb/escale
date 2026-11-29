"""S013 — on a phone, the app keeps its data and settings in the app's own storage."""

from __future__ import annotations

from pathlib import Path
from typing import cast

import flet as ft
import pytest

from escale_flet.app import storage_dirs
from escale_flet.testing import FakePage

XDG = {"XDG_DATA_HOME": "/home/jane/.local/share", "XDG_CONFIG_HOME": "/home/jane/.config"}


def page(platform: ft.PagePlatform, web: bool = False) -> ft.Page:
    return cast(ft.Page, FakePage(platform=platform, web=web))


@pytest.mark.parametrize("platform", [ft.PagePlatform.ANDROID, ft.PagePlatform.IOS])
def test_a_phone_uses_the_app_s_storage(platform: ft.PagePlatform) -> None:
    env = {**XDG, "FLET_APP_STORAGE_DATA": "/data/user/0/app/files"}
    data, config = storage_dirs(page(platform), env)
    assert data == Path("/data/user/0/app/files/escale")
    assert config == Path("/data/user/0/app/files/escale")


def test_linux_keeps_the_xdg_folders_even_inside_a_flet_app() -> None:
    env = {**XDG, "FLET_APP_STORAGE_DATA": "/home/jane/.local/share/flet-app"}
    data, config = storage_dirs(page(ft.PagePlatform.LINUX), env)
    assert data == Path("/home/jane/.local/share/escale")
    assert config == Path("/home/jane/.config/escale")


def test_a_phone_browser_on_the_web_server_keeps_the_server_s_folders() -> None:
    env = {**XDG, "FLET_APP_STORAGE_DATA": "/srv/flet"}
    data, _ = storage_dirs(page(ft.PagePlatform.ANDROID, web=True), env)
    assert data == Path("/home/jane/.local/share/escale")


def test_a_phone_without_app_storage_falls_back_to_the_xdg_folders() -> None:
    data, _ = storage_dirs(page(ft.PagePlatform.ANDROID), XDG)
    assert data == Path("/home/jane/.local/share/escale")
