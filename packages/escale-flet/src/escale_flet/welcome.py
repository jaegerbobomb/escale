"""The welcome page of a first launch (S059): connect Nextcloud or go on without sync,
and the online services, each off."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import flet as ft

from escale_core.i18n import N_, tr
from escale_core.settings import NetworkSources
from escale_flet.preferences import sources_group

TITLE = N_("Welcome to Escale")
TEXT = N_(
    "Your tickets and bookings, in one timeline. Sync them with your Nextcloud, "
    "or keep them on this device: nothing leaves it unless you choose."
)
CONNECT = N_("Connect Nextcloud…")
SKIP = N_("Use Without Sync")


def welcome_page(
    sources: NetworkSources | None,
    on_connect: Callable[[Any], Any],
    on_skip: Callable[[Any], Any],
) -> ft.Control:
    """libadwaita's status page, with the two choices as pill buttons."""
    pill = ft.RoundedRectangleBorder(radius=20)
    parts: list[ft.Control] = [
        ft.Icon(ft.Icons.LUGGAGE_OUTLINED, size=72, opacity=0.5),
        ft.Text(tr(TITLE), theme_style=ft.TextThemeStyle.HEADLINE_SMALL),
        ft.Text(tr(TEXT), opacity=0.7, text_align=ft.TextAlign.CENTER),
        ft.Container(height=8),
        ft.FilledButton(tr(CONNECT), on_click=on_connect, style=ft.ButtonStyle(shape=pill)),
        ft.TextButton(tr(SKIP), on_click=on_skip, style=ft.ButtonStyle(shape=pill)),
    ]
    if sources is not None:
        parts += [ft.Container(height=16), sources_group(sources)]
    text = ft.Container(
        ft.Column(parts, spacing=12, horizontal_alignment=ft.CrossAxisAlignment.CENTER, tight=True),
        max_width=440,  # narrower on a phone (2026-12-30: 440 px was cut on 412)
        padding=ft.Padding.symmetric(horizontal=16, vertical=24),
    )
    # What scrolls takes the window's width, so that its scrollbar is at the window's
    # edge, not beside the text (2026-12-29).
    return ft.Column(
        [
            ft.Container(  # painted, so that the wheel scrolls from the margins too
                text,
                alignment=ft.Alignment.TOP_CENTER,
                bgcolor=ft.Colors.TRANSPARENT,
            )
        ],
        scroll=ft.ScrollMode.AUTO,
        expand=True,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        data={"welcome": True},
    )
