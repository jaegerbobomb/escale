"""Choosing what to add by hand (S018): "Add → Add a booking…", and "Add a booking" on an
import that found nothing.

An action dialog (ADR-0008) listing the kinds of booking as activatable rows in a boxed
list; a kind whose editor does not exist yet is insensitive. Under 450 px it is a bottom
sheet, as the editors are.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import flet as ft

from escale_core.i18n import N_, tr
from escale_flet.editor import WIDTH
from escale_flet.theme import clear_of_system_bars

KINDS: tuple[tuple[str, str, ft.IconData, bool], ...] = (
    ("stay", N_("Stay"), ft.Icons.HOTEL_OUTLINED, True),
    ("flight", N_("Flight"), ft.Icons.FLIGHT_OUTLINED, True),  # S029b
    ("train", N_("Train"), ft.Icons.TRAIN_OUTLINED, True),  # S012
    ("bus", N_("Bus"), ft.Icons.DIRECTIONS_BUS_OUTLINED, True),  # S030
    ("ferry", N_("Ferry"), ft.Icons.DIRECTIONS_BOAT_OUTLINED, True),  # S030
    ("event", N_("Event"), ft.Icons.LOCAL_ACTIVITY_OUTLINED, True),  # S031a
    ("restaurant", N_("Restaurant"), ft.Icons.RESTAURANT_OUTLINED, True),  # S031a
)
"""Key, label, icon, and whether its editor exists."""
TITLE = N_("Add Manually")


def _row(key: str, label: str, icon: ft.IconData, enabled: bool, on_pick: Any) -> ft.Control:
    dim = None if enabled else ft.Colors.with_opacity(0.38, ft.Colors.ON_SURFACE)
    return ft.ListTile(
        leading=ft.Icon(icon),
        title=ft.Text(label),
        trailing=ft.Icon(ft.Icons.CHEVRON_RIGHT, color=dim),  # insensitive as the row
        disabled=not enabled,
        on_click=(lambda _: on_pick(key)) if enabled else None,
        data={"manual_kind": key},
    )


def kind_chooser(
    on_pick: Callable[[str], Any],
    on_cancel: Callable[[Any], Any],
    sheet: bool = False,
) -> ft.AlertDialog | ft.BottomSheet:
    """The kinds of booking to add; ``on_pick`` gets the chosen kind's key."""
    rows: list[ft.Control] = []
    for key, label, icon, enabled in KINDS:
        if rows:
            rows.append(ft.Divider(height=1, thickness=1, color=ft.Colors.OUTLINE_VARIANT))
        rows.append(_row(key, tr(label), icon, enabled, on_pick))
    boxed = ft.Container(
        ft.Column(rows, spacing=0, tight=True),
        bgcolor=ft.Colors.SURFACE_CONTAINER,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        border_radius=12,
    )
    header = ft.Row(
        [
            ft.TextButton(tr("Cancel"), on_click=on_cancel),
            ft.Text(
                tr(TITLE),
                size=17,
                weight=ft.FontWeight.W_700,
                expand=True,
                text_align=ft.TextAlign.CENTER,
            ),
            ft.Container(width=64),  # balances "Cancel": the heading stays centred
        ]
    )
    if sheet:
        return ft.BottomSheet(
            clear_of_system_bars(
                ft.Container(
                    ft.Column([header, boxed], spacing=12, tight=True, scroll=ft.ScrollMode.AUTO),
                    padding=ft.Padding.only(left=16, right=16, bottom=16),
                )
            ),
            show_drag_handle=True,
            data={"manual_kinds": True},
        )
    return ft.AlertDialog(
        modal=False,
        title=header,
        content=ft.Container(boxed, width=WIDTH),
        shape=ft.RoundedRectangleBorder(radius=14),
        data={"manual_kinds": True},
    )
