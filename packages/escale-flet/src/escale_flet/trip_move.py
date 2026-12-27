"""The "Move to Another Trip" window (S036c): the other trips, by name and dates."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Sequence
from typing import Any

import flet as ft

from escale_core.i18n import tr
from escale_core.trips import Trip
from escale_flet.theme import clear_of_system_bars
from escale_flet.timeline import date_range


def move_dialog(
    trips: Sequence[Trip],
    on_move: Callable[[Trip], Awaitable[None]],
    on_cancel: Callable[[Any], Any],
    sheet: bool = False,
) -> ft.AlertDialog | ft.BottomSheet:
    entries: list[ft.Control] = [
        ft.Container(
            ft.Column(
                [
                    ft.Text(trip.name, size=14, weight=ft.FontWeight.W_600),
                    ft.Text(
                        date_range(trip.start, trip.end),
                        size=12,
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    ),
                ],
                spacing=0,
                tight=True,
            ),
            padding=ft.Padding.symmetric(horizontal=12, vertical=8),
            border_radius=8,
            on_click=lambda _, trip=trip: on_move(trip),
            data={"move_to": i},
        )
        for i, trip in enumerate(trips)
    ]
    title = ft.Text(tr("Move to Another Trip"), size=17, weight=ft.FontWeight.W_700)
    listing = ft.Column(entries, spacing=2, tight=True, scroll=ft.ScrollMode.AUTO)
    cancel = ft.TextButton(tr("Cancel"), on_click=on_cancel)
    data = {"move_booking": True}
    if sheet:
        return ft.BottomSheet(
            clear_of_system_bars(
                ft.Container(
                    ft.Column(
                        [
                            ft.Row(
                                [cancel, title, ft.Container(width=64)],
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            ),
                            listing,
                        ],
                        spacing=12,
                        tight=True,
                        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    ),
                    padding=ft.Padding.only(left=16, right=16, bottom=16),
                )
            ),
            show_drag_handle=True,
            data=data,
        )
    return ft.AlertDialog(
        modal=False,
        title=title,
        content=ft.Container(ft.Column([listing], tight=True), width=360),
        actions=[cancel],
        shape=ft.RoundedRectangleBorder(radius=14),
        data=data,
    )
