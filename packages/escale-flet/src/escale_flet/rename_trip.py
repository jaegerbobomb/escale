"""The "Rename this trip" window (S036a): one entry, prefilled with the trip's name.

An empty name gives the trip back the name Escale picks (its town)."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

import flet as ft

from escale_core.i18n import tr
from escale_flet.theme import clear_of_system_bars


def rename_dialog(
    name: str,
    on_rename: Callable[[str], Awaitable[None]],
    on_cancel: Callable[[Any], Any],
    sheet: bool = False,
) -> tuple[ft.AlertDialog | ft.BottomSheet, ft.TextField]:
    """The window, and its entry (read again when the window crosses 450 px)."""
    field = ft.TextField(
        label=tr("Trip name"),
        value=name,
        autofocus=True,
        helper=tr("Empty: named after its town."),
        data={"field": "trip_name"},
    )

    async def rename(_: Any) -> None:
        await on_rename(field.value or "")

    field.on_submit = rename
    cancel = ft.TextButton(tr("Cancel"), on_click=on_cancel)
    save = ft.FilledButton(tr("Rename"), on_click=rename)
    title = ft.Text(tr("Rename Trip"), size=17, weight=ft.FontWeight.W_700)
    data = {"rename_trip": True}
    if sheet:
        return ft.BottomSheet(
            clear_of_system_bars(
                ft.Container(
                    ft.Column(
                        [
                            ft.Row(
                                [cancel, title, save],
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            ),
                            field,
                        ],
                        spacing=16,
                        tight=True,
                        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    ),
                    padding=ft.Padding.only(left=16, right=16, bottom=16),
                )
            ),
            show_drag_handle=True,
            data=data,
        ), field
    return ft.AlertDialog(
        modal=False,
        title=title,
        content=ft.Container(field, width=360),
        actions=[cancel, save],
        shape=ft.RoundedRectangleBorder(radius=14),
        data=data,
    ), field
