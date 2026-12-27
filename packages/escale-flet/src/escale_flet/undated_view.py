"""Bookings with no date at all (S080): a card at the end of "My trips", and their list.

Such a booking is in no trip, as it has no day to be put on; it is listed here so that
nothing Escale keeps is hidden. Its detail gives it a date (its editor) or deletes it.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

import flet as ft

from escale_core.extraction import ExtractedReservation
from escale_core.i18n import N_, tr
from escale_flet.timeline import _ICONS, CARD_RADIUS, MAX_WIDTH, _title

TITLE = N_("Without a date")


def undated_card(count: int, on_open: Callable[[Any], Any]) -> ft.Control:
    soft = ft.Colors.with_opacity(0.10, ft.Colors.ON_SURFACE)
    return ft.Container(
        ft.Row(
            [
                ft.Container(
                    ft.Icon(ft.Icons.EVENT_BUSY_OUTLINED, size=18),
                    width=36,
                    height=36,
                    border_radius=10,
                    bgcolor=soft,
                    alignment=ft.Alignment.CENTER,
                ),
                ft.Column(
                    [
                        ft.Text(f"{tr(TITLE)} · {count}", size=16, weight=ft.FontWeight.W_700),
                        ft.Text(
                            tr(
                                "Bookings Escale cannot put on a day: "
                                "give them a date or delete them."
                            ),
                            size=12.5,
                            color=ft.Colors.ON_SURFACE_VARIANT,
                        ),
                    ],
                    spacing=3,
                    expand=True,
                ),
                ft.Icon(ft.Icons.CHEVRON_RIGHT, color=ft.Colors.ON_SURFACE_VARIANT),
            ],
            spacing=12,
        ),
        padding=ft.Padding.symmetric(horizontal=14, vertical=12),
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        border_radius=CARD_RADIUS,
        bgcolor=ft.Colors.SURFACE_CONTAINER,
        on_click=on_open,
        ink=True,
        data={"undated_card": True},
    )


def _row(r: ExtractedReservation, n: int, on_open: Callable[[Any], Any]) -> ft.Control:
    detail = " · ".join(x for x in (r.reference,) if x)
    return ft.ListTile(
        leading=ft.Icon(_ICONS.get(r.type, ft.Icons.EVENT_NOTE_OUTLINED)),
        title=ft.Text(_title(r)),
        subtitle=ft.Text(detail) if detail else None,
        trailing=ft.Icon(ft.Icons.CHEVRON_RIGHT, color=ft.Colors.ON_SURFACE_VARIANT),
        on_click=on_open,
        data={"undated_booking": n},
    )


def undated_page(
    reservations: Sequence[ExtractedReservation],
    on_open: Callable[[ExtractedReservation], Any],
) -> ft.Control:
    def opener(r: ExtractedReservation) -> Callable[[Any], Any]:
        return lambda _: on_open(r)

    rows: list[ft.Control] = []
    for n, r in enumerate(reservations):
        if rows:
            rows.append(ft.Divider(height=1, thickness=1, color=ft.Colors.OUTLINE_VARIANT))
        rows.append(_row(r, n, opener(r)))
    return ft.Container(
        ft.Column(
            [
                ft.Text(
                    tr("Open a booking to give it a date, or to delete it."),
                    color=ft.Colors.ON_SURFACE_VARIANT,
                ),
                ft.Container(
                    ft.Column(rows, spacing=0, tight=True),
                    bgcolor=ft.Colors.SURFACE_CONTAINER,
                    border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                    border_radius=CARD_RADIUS,
                ),
            ],
            spacing=12,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        ),
        padding=ft.Padding.symmetric(horizontal=16, vertical=14),
        max_width=MAX_WIDTH,
        expand=True,
    )
