"""The places OpenStreetMap found for a stay (S023a): an action dialog (ADR-0008) with the
candidates as activatable rows in a boxed list, and OpenStreetMap's attribution. Under
450 px it is a bottom sheet, as the editors are."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

import flet as ft

from escale_core.osm import ATTRIBUTION, Candidate
from escale_flet.editor import WIDTH

TITLE = "OpenStreetMap"


def _where(c: Candidate) -> str:
    return " · ".join(p for p in (c.kind, ", ".join(p for p in (c.street, c.city) if p)) if p)


def candidates_dialog(
    found: Sequence[Candidate],
    looked_for: str,
    on_pick: Callable[[Candidate], Any],
    on_cancel: Callable[[Any], Any],
    sheet: bool = False,
) -> ft.AlertDialog | ft.BottomSheet:
    """``on_pick`` gets the chosen candidate; ``looked_for`` says what was searched."""
    rows: list[ft.Control] = []
    for index, c in enumerate(found):
        if rows:
            rows.append(ft.Divider(height=1, thickness=1, color=ft.Colors.OUTLINE_VARIANT))

        async def pick(_: Any, c: Candidate = c) -> None:
            await on_pick(c)

        rows.append(
            ft.ListTile(
                title=ft.Text(c.name),
                subtitle=ft.Text(_where(c)),
                trailing=ft.Icon(ft.Icons.CHEVRON_RIGHT),
                on_click=pick,
                data={"candidate": index},
            )
        )
    body: list[ft.Control] = (
        [
            ft.Container(
                ft.Column(rows, spacing=0, tight=True),
                bgcolor=ft.Colors.SURFACE_CONTAINER,
                border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                border_radius=12,
            )
        ]
        if found
        else [ft.Text(f"Nothing found in OpenStreetMap for {looked_for}.")]
    )
    body.append(ft.Text(ATTRIBUTION, size=12, color=ft.Colors.ON_SURFACE_VARIANT))
    header = ft.Row(
        [
            ft.TextButton("Cancel", on_click=on_cancel),
            ft.Text(
                TITLE,
                size=17,
                weight=ft.FontWeight.W_700,
                expand=True,
                text_align=ft.TextAlign.CENTER,
            ),
            ft.Container(width=64),  # balances "Cancel": the heading stays centred
        ]
    )
    content = ft.Column(body, spacing=10, tight=True)
    data = {"osm_candidates": True}
    if sheet:
        return ft.BottomSheet(
            ft.Container(
                ft.Column([header, content], spacing=12, tight=True, scroll=ft.ScrollMode.AUTO),
                padding=ft.Padding.only(left=16, right=16, bottom=16),
            ),
            show_drag_handle=True,
            data=data,
        )
    return ft.AlertDialog(
        modal=False,
        title=header,
        content=ft.Container(content, width=WIDTH),
        shape=ft.RoundedRectangleBorder(radius=14),
        scrollable=True,
        data=data,
    )
