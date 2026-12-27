"""The "Split trip" window (S036b): the trip's bookings but the first; choosing one
starts a new trip with it."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import replace
from typing import Any

import flet as ft

from escale_core.extraction import ExtractedReservation
from escale_core.i18n import N_, tr
from escale_core.trips import Trip
from escale_flet.theme import clear_of_system_bars
from escale_flet.timeline import jump_entries

HINT = N_("The new trip starts with the booking you choose.")


def split_dialog(
    trip: Trip,
    on_split: Callable[[ExtractedReservation], Awaitable[None]],
    on_cancel: Callable[[Any], Any],
    sheet: bool = False,
) -> ft.AlertDialog | ft.BottomSheet:
    entries = jump_entries(replace(trip, reservations=trip.reservations[1:]), on_split)
    title = ft.Text(tr("Split Trip"), size=17, weight=ft.FontWeight.W_700)
    hint = ft.Text(tr(HINT), size=13, color=ft.Colors.ON_SURFACE_VARIANT)
    listing = ft.Column(entries, spacing=2, tight=True, scroll=ft.ScrollMode.AUTO)
    cancel = ft.TextButton(tr("Cancel"), on_click=on_cancel)
    data = {"split_trip": True}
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
                            hint,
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
        content=ft.Container(
            ft.Column([hint, listing], spacing=12, tight=True), width=360, height=None
        ),
        actions=[cancel],
        shape=ft.RoundedRectangleBorder(radius=14),
        data=data,
    )
