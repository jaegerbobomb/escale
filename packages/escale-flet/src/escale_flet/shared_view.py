"""A place shared from a maps app (S019): paste it, then see what Escale understood.

Paste window, as "Rename this trip" (S036a): one multi-line entry. Then the import
sheet's look (S004): the place as a card, "Add as a stay", or why nothing was found.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

import flet as ft

from escale_core.countries import country_name
from escale_core.osm import Candidate
from escale_flet.import_sheet import _row, _sheet
from escale_flet.theme import clear_of_system_bars

HINT = "A Google Maps link, a CoMaps place, or a name and an address"
NOTHING = "Escale recognised no place in what was pasted."
LINKS_OFF = (
    "This is a Google Maps short link: the place is only in the page it leads to. Turn "
    "on “Google Maps links” in Preferences to let Escale ask Google once, or "
    "share the place's name and address as text instead."
)
OFFLINE = "Google could not be reached to read the link. Try again with network."


def paste_dialog(
    on_continue: Callable[[str], Awaitable[None]],
    on_cancel: Callable[[Any], Any],
    sheet: bool = False,
) -> tuple[ft.AlertDialog | ft.BottomSheet, ft.TextField]:
    field = ft.TextField(
        label="Shared place or link",
        hint_text=HINT,
        multiline=True,
        min_lines=3,
        max_lines=6,
        autofocus=True,
        data={"field": "shared_place"},
    )

    async def go(_: Any) -> None:
        await on_continue(field.value or "")

    cancel = ft.TextButton("Cancel", on_click=on_cancel)
    ok = ft.FilledButton("Continue", on_click=go)
    title = ft.Text("Paste", size=17, weight=ft.FontWeight.W_700)
    data = {"shared_place": True}
    if sheet:
        return ft.BottomSheet(
            clear_of_system_bars(
                ft.Container(
                    ft.Column(
                        [
                            ft.Row(
                                [cancel, title, ok], alignment=ft.MainAxisAlignment.SPACE_BETWEEN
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
        content=ft.Container(field, width=420),
        actions=[cancel, ok],
        shape=ft.RoundedRectangleBorder(radius=14),
        data=data,
    ), field


def _address(c: Candidate) -> str:
    town = " ".join(p for p in (c.postal_code, c.city) if p)
    return ", ".join(p for p in (c.street, town, country_name(c.country)) if p)  # S077


def place_sheet(
    found: Candidate | None,
    on_stay: Callable[[Any], Any],
    on_manual: Callable[[Any], Any],
    on_cancel: Callable[[Any], Any],
    why: str = NOTHING,
) -> ft.BottomSheet:
    """What was understood, to add as a stay; else ``why`` and "Add a booking"."""
    cancel = ft.TextButton("Cancel", on_click=on_cancel)
    if found is None:
        return _sheet(
            "No place recognised",
            [ft.Text(why)],
            [cancel, ft.Button("Add a booking", on_click=on_manual)],
        )
    lines: list[ft.Control] = [
        ft.Text(found.name or "Unnamed place", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        ft.Divider(height=8),
    ]
    if _address(found):
        lines.append(_row("Address", _address(found)))
    if found.latitude and found.longitude:
        lines.append(_row("Coordinates", f"{found.latitude}, {found.longitude}"))
    card = ft.Container(
        ft.Column(lines, spacing=6),
        padding=16,
        bgcolor=ft.Colors.SURFACE_CONTAINER,
        border=ft.Border.all(1, ft.Colors.OUTLINE),
        border_radius=12,
        data={"shared_found": found.name},
    )
    note = ft.Text(
        "Check before adding: the dates are yours to set.", color=ft.Colors.ON_SURFACE_VARIANT
    )
    return _sheet(
        "Place found", [note, card], [cancel, ft.FilledButton("Add as a stay", on_click=on_stay)]
    )
