"""The "New outing" window (S033): a name and a day; "New trip" (S074): a name, a first
and a last day. A bottom sheet on a phone."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import date, datetime
from typing import Any

import flet as ft

from escale_core.i18n import tr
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
    title = ft.Text(tr("New Outing"), size=17, weight=ft.FontWeight.W_700)
    name_field = ft.TextField(
        label=tr("Name"), value=name, autofocus=True, data={"field": "outing_name"}
    )
    day_field = ft.TextField(
        label=tr("Day"), value=day, hint_text=tr(DATE), data={"field": "outing_day"}
    )
    create = ft.FilledButton(tr("Create"))
    problem = ft.Text("", size=13, color=ft.Colors.ERROR, visible=False)

    def check(_: Any = None) -> None:
        bad_day = parse_day(day_field.value or "") is None
        create.disabled = not (name_field.value or "").strip() or bad_day
        problem.value = tr("The day is written {date}.").format(date=tr(DATE)) if bad_day else ""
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
        day_field.suffix_icon = picker_button("outing_day", tr(DATE), day_field, check, show)
    check()
    window = _window(
        title, [name_field, day_field, problem], on_cancel, create, "new_outing", sheet
    )
    return window, name_field, day_field


def trip_dialog(
    name: str,
    first: str,
    last: str,
    on_create: Callable[[str, date, date], Awaitable[None]],
    on_cancel: Callable[[Any], Any],
    show: Callable[[ft.DialogControl], None] | None = None,
    sheet: bool = False,
) -> tuple[ft.AlertDialog | ft.BottomSheet, ft.TextField, ft.TextField, ft.TextField]:
    """The "New trip" window and its three entries (S074)."""
    title = ft.Text(tr("New Trip"), size=17, weight=ft.FontWeight.W_700)
    name_field = ft.TextField(
        label=tr("Name"), value=name, autofocus=True, data={"field": "trip_name"}
    )
    first_field = ft.TextField(
        label=tr("First day"), value=first, hint_text=tr(DATE), data={"field": "trip_first"}
    )
    last_field = ft.TextField(
        label=tr("Last day"), value=last, hint_text=tr(DATE), data={"field": "trip_last"}
    )
    create = ft.FilledButton(tr("Create"))
    problem = ft.Text("", size=13, color=ft.Colors.ERROR, visible=False)

    def check(_: Any = None) -> None:
        begins = parse_day(first_field.value or "")
        ends = parse_day(last_field.value or "")
        if begins is None or ends is None:
            problem.value = tr("The days are written {date}.").format(date=tr(DATE))
        elif ends < begins:
            problem.value = tr("The last day comes after the first.")
        else:
            problem.value = ""
        problem.visible = bool(problem.value)
        create.disabled = not (name_field.value or "").strip() or problem.visible

    async def created(_: Any) -> None:
        check()
        begins = parse_day(first_field.value or "")
        ends = parse_day(last_field.value or "")
        if not create.disabled and begins is not None and ends is not None:
            await on_create((name_field.value or "").strip(), begins, ends)

    for field in (name_field, first_field, last_field):
        field.on_change = check
    name_field.on_submit = created
    create.on_click = created
    if show is not None:
        first_field.suffix_icon = picker_button("trip_first", tr(DATE), first_field, check, show)
        last_field.suffix_icon = picker_button("trip_last", tr(DATE), last_field, check, show)
    check()
    fields: list[ft.Control] = [name_field, first_field, last_field, problem]
    window = _window(title, fields, on_cancel, create, "new_trip", sheet)
    return window, name_field, first_field, last_field


def _window(
    title: ft.Text,
    controls: list[ft.Control],
    on_cancel: Callable[[Any], Any],
    create: ft.FilledButton,
    tag: str,
    sheet: bool,
) -> ft.AlertDialog | ft.BottomSheet:
    cancel = ft.TextButton(tr("Cancel"), on_click=on_cancel)
    fields = ft.Column(
        controls,
        spacing=12,
        tight=True,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )
    data = {tag: True}
    if sheet:
        return ft.BottomSheet(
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
        )
    return ft.AlertDialog(
        modal=False,
        title=title,
        content=ft.Container(fields, width=360),
        actions=[cancel, create],
        shape=ft.RoundedRectangleBorder(radius=14),
        data=data,
    )
