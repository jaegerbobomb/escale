"""The next departures from a train's or bus's station (S086): a sheet that lists them.

What is asked, and of whom, is the core's (``escale_core.departures``): the sheet only
shows a ``Board``.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import timedelta, tzinfo
from typing import Any

import flet as ft

from escale_core.departures import Board, BoardQuery, Departure
from escale_core.i18n import N_, tr
from escale_flet.connections_view import SAID, asking
from escale_flet.import_sheet import _sheet
from escale_flet.testing import walk
from escale_flet.timeline import chip

TITLE = N_("Departures")
NONE_FOUND = N_("No departure found from {after}.")
_LATE = timedelta(minutes=1)


def _dim(text: str) -> ft.Text:
    return ft.Text(text, size=12.5, color=ft.Colors.ON_SURFACE_VARIANT)


def departure_row(departure: Departure, zone: tzinfo | None) -> ft.Control:
    """Its time (struck through and the expected one in red when late), its line and
    direction, its platform; "Cancelled" in red."""
    booked = departure.scheduled.astimezone(zone)
    expected = departure.expected.astimezone(zone) if departure.expected else None
    late = expected is not None and abs(expected - booked) >= _LATE
    clock: list[ft.Control] = [
        ft.Text(
            f"{booked:%H:%M}",
            weight=ft.FontWeight.W_600 if not late else None,
            size=14 if not late else 12,
            color=ft.Colors.ON_SURFACE_VARIANT if late else None,
            style=ft.TextStyle(decoration=ft.TextDecoration.LINE_THROUGH)
            if late or departure.cancelled
            else None,
        )
    ]
    if late and expected is not None:
        clock.append(
            ft.Text(f"{expected:%H:%M}", weight=ft.FontWeight.W_600, color=ft.Colors.ERROR)
        )
    where: list[ft.Control] = [ft.Text(departure.line, weight=ft.FontWeight.W_600)]
    if departure.direction:
        where.append(_dim(departure.direction))
    badges: list[ft.Control] = []
    if departure.cancelled:
        badges.append(chip(tr("Cancelled"), "error"))
    elif departure.platform:
        badges.append(chip(tr("Platform {platform}").format(platform=departure.platform)))
    return ft.Container(
        ft.Row(
            [
                ft.Container(ft.Column(clock, spacing=0, tight=True), width=56),
                ft.Column(where, spacing=0, tight=True, expand=True),
                *badges,
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=ft.Padding.symmetric(horizontal=16, vertical=8),
        data={"departure": departure},
    )


def departures_body(
    found: Board, query: BoardQuery | None, zone: tzinfo | None
) -> list[ft.Control]:
    """The departures in a boxed list, or why there are none."""
    if found.reason is not None:
        return [ft.Text(tr(SAID[found.reason]), data={"departures_said": found.reason})]
    if not found.departures:
        after = f"{query.after.astimezone(zone):%H:%M}" if query is not None else "now"
        return [ft.Text(tr(NONE_FOUND).format(after=after), data={"departures_said": None})]
    rows: list[ft.Control] = []
    for i, departure in enumerate(found.departures):
        if i:
            rows.append(ft.Divider(height=1))
        rows.append(departure_row(departure, zone))
    return [
        ft.Container(
            ft.Column(rows, spacing=0, tight=True),
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            border_radius=12,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        ),
        _dim(tr("Departures from Transitous")),
    ]


def departures_sheet(
    query: BoardQuery | None, zone: tzinfo | None, on_close: Callable[[Any], Any]
) -> tuple[ft.BottomSheet, ft.Column]:
    """The sheet, still asking, and the column its answer goes in."""
    where = []
    if query is not None:
        where = [
            _dim(
                tr("{name} · from {astimezone}").format(
                    name=query.station.name, astimezone=f"{query.after.astimezone(zone):%H:%M}"
                )
            )
        ]
    holder = ft.Column(asking(), spacing=8, tight=True, data={"departures": True})
    sheet = _sheet(tr(TITLE), [*where, holder], [ft.TextButton(tr("Close"), on_click=on_close)])
    sheet.scrollable = True  # as tall as what it says, up to the whole window
    for c in walk(sheet):
        if isinstance(c, ft.Column) and isinstance(c.data, dict) and c.data.get("sheet_body"):
            c.expand, c.expand_loose = False, False
    return sheet, holder
