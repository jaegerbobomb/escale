"""About Escale (S070): which build runs, its licence, and where the project lives.

As libadwaita's ``AdwAboutDialog``: the icon, the name, the version, a short summary,
then the links. On a test APK the version carries its commit and CI build
(``ESCALE_BUILD``, written next to the app by CI, S069).
"""

from __future__ import annotations

import os
from collections.abc import Callable
from importlib.metadata import PackageNotFoundError, version
from typing import Any

import flet as ft

from escale_core.i18n import N_, tr
from escale_flet.preferences import WIDTH
from escale_flet.stay_view import facts
from escale_flet.theme import clear_of_system_bars

PROJECT = "https://github.com/jaegerbobomb/escale"
ISSUES = PROJECT + "/issues"
LICENCE = "GPL-3.0-or-later"
SUMMARY = N_("A privacy-first travel companion, compatible with KDE Itinerary.")
DATA_CREDITS = N_(
    "Airports, airlines and countries: Wikidata (CC0). Airport time zones: © "
    "OpenStreetMap contributors (ODbL)."
)
"""The tables shipped with the app and what their licences ask (S029b)."""


def version_text() -> str:
    """``Version 0.42.0``, with ``(commit, build N)`` on a test APK."""
    try:
        text = tr("Version {version}").format(version=version("escale-flet"))
    except PackageNotFoundError:
        text = tr("Version unknown")
    build = os.environ.get("ESCALE_BUILD", "").strip()
    return f"{text} ({build})" if build else text


def _link(label: str, url: str, on_link: Callable[[str], Any]) -> ft.Control:
    async def open_it(_: Any) -> None:
        await on_link(url)

    return ft.Container(
        ft.Row(
            [
                ft.Text(label, size=14, expand=True),
                ft.Icon(ft.Icons.OPEN_IN_NEW, size=16, color=ft.Colors.ON_SURFACE_VARIANT),
            ]
        ),
        padding=ft.Padding.symmetric(horizontal=16, vertical=14),
        on_click=open_it,
        tooltip=url,
        data={"link": url},
    )


def about_dialog(
    on_close: Callable[[Any], Any], on_link: Callable[[str], Any], sheet: bool = False
) -> ft.AlertDialog | ft.BottomSheet:
    header = ft.Row(
        [
            ft.Container(width=40),
            ft.Text(
                tr("About"),
                size=17,
                weight=ft.FontWeight.W_700,
                expand=True,
                text_align=ft.TextAlign.CENTER,
            ),
            ft.IconButton(
                ft.Icons.CLOSE, tooltip=tr("Close"), on_click=on_close, data={"close": True}
            ),
        ]
    )
    body = ft.Column(
        [
            ft.Image(src="icon.png", width=96, height=96),
            ft.Text("Escale", size=22, weight=ft.FontWeight.W_700),
            ft.Text(version_text(), size=14, color=ft.Colors.ON_SURFACE_VARIANT, selectable=True),
            ft.Text(tr(SUMMARY), size=14, text_align=ft.TextAlign.CENTER),
            ft.Container(height=4),
            facts(
                [
                    _link(tr("Project on GitHub"), PROJECT, on_link),
                    _link(tr("Report an issue"), ISSUES, on_link),
                ]
            ),
            ft.Text(
                tr("Free software under the {licence} licence.").format(licence=LICENCE),
                size=12.5,
                color=ft.Colors.ON_SURFACE_VARIANT,
                text_align=ft.TextAlign.CENTER,
            ),
            ft.Text(
                tr(DATA_CREDITS),
                size=12.5,
                color=ft.Colors.ON_SURFACE_VARIANT,
                text_align=ft.TextAlign.CENTER,
            ),
        ],
        spacing=8,
        tight=True,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
    )
    data = {"about": True}
    if sheet:
        return ft.BottomSheet(
            clear_of_system_bars(
                ft.Container(
                    ft.Column([header, body], spacing=12, tight=True, scroll=ft.ScrollMode.AUTO),
                    padding=ft.Padding.only(left=16, right=16, bottom=16),
                )
            ),
            show_drag_handle=True,
            scrollable=True,
            data=data,
        )
    return ft.AlertDialog(
        modal=False,
        title=header,
        content=ft.Container(body, width=WIDTH * 0.8),
        shape=ft.RoundedRectangleBorder(radius=14),
        data=data,
    )
