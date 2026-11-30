"""The "New outing" window (S033): a name and a day; a bottom sheet on a phone."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import date, datetime
from typing import Any

import flet as ft

from escale_flet.editor import DATE, picker_button
from escale_flet.theme import clear_of_system_bars


def parse_day(value: str) -> date | None:
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


def outing_dialog(
    name: str,
    day: str,
    on_create: Callable[[str, date], Awaitable[None]],
    on_cancel: Callable[[Any], Any],
    show: Callable[[ft.DialogControl], None] | None = None,
    sheet: bool = False,
) -> tuple[ft.AlertDialog | ft.BottomSheet, ft.TextField, ft.TextField]:
    """The window and its two entries (read again when the window crosses 450 px)."""
    title = ft.Text("New Outing", size=17, weight=ft.FontWeight.W_700)
    name_field = ft.TextField(
        label="Name", value=name, autofocus=True, data={"field": "outing_name"}
    )
    day_field = ft.TextField(label="Day", value=day, hint_text=DATE, data={"field": "outing_day"})
    create = ft.FilledButton("Create")
    problem = ft.Text("", size=13, color=ft.Colors.ERROR, visible=False)

    def check(_: Any = None) -> None:
        bad_day = parse_day(day_field.value or "") is None
        create.disabled = not (name_field.value or "").strip() or bad_day
        problem.value = f"The day is written {DATE}." if bad_day else ""
        problem.visible = bad_day

    async def created(_: Any) -> None:
        check()
        chosen = parse_day(day_field.value or "")
        if not create.disabled and chosen is not None:
            await on_create((name_field.value or "").strip(), chosen)

    name_field.on_change = check
    day_field.on_change = check
    name_field.on_submit = created
    create.on_click = created
    if show is not None:
        day_field.suffix_icon = picker_button("outing_day", DATE, day_field, check, show)
    check()
    cancel = ft.TextButton("Cancel", on_click=on_cancel)
    fields = ft.Column(
        [name_field, day_field, problem],
        spacing=12,
        tight=True,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )
    data = {"new_outing": True}
    if sheet:
        return (
            ft.BottomSheet(
                clear_of_system_bars(
                    ft.Container(
                        ft.Column(
                            [
                                ft.Row(
                                    [cancel, title, create],
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                ),
                                fields,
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
            ),
            name_field,
            day_field,
        )
    return (
        ft.AlertDialog(
            modal=False,
            title=title,
            content=ft.Container(fields, width=360),
            actions=[cancel, create],
            shape=ft.RoundedRectangleBorder(radius=14),
            data=data,
        ),
        name_field,
        day_field,
    )
