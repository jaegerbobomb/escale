"""The Statistics tab (S037): a year's trips, distance, CO₂, nights and countries."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

import flet as ft

from escale_core.statistics import EMISSIONS, ModeStats, Summary
from escale_flet.timeline import CARD_RADIUS, MAX_WIDTH

ALL = "all"
NARROW_SPACE = chr(0x202F)
"""Between thousands, as in "1 234 km"."""

MODE_LABELS = {
    "flight": ("Flights", ft.Icons.FLIGHT),
    "train": ("Trains", ft.Icons.TRAIN_OUTLINED),
    "bus": ("Buses", ft.Icons.DIRECTIONS_BUS_OUTLINED),
    "boat": ("Ferries", ft.Icons.DIRECTIONS_BOAT_OUTLINED),
    "car": ("Car rentals", ft.Icons.DIRECTIONS_CAR_OUTLINED),
}

NOTE = (
    "CO₂ is an estimate per passenger: the distance as the crow flies times an average "
    "per mode (g/km: flight {flight}, train {train}, bus {bus}, ferry {boat}, "
    "car {car}), the figures KDE Itinerary uses."
).format(**EMISSIONS)


def number(value: float) -> str:
    """``1234.4`` as ``1 234``, with a narrow no-break space."""
    return f"{round(value):,}".replace(",", NARROW_SPACE)


def weight(kg: float) -> str:
    return f"{number(kg / 1000)} t" if kg >= 10_000 else f"{number(kg)} kg"


def _dim(text: str, size: float = 12.5) -> ft.Text:
    return ft.Text(text, size=size, color=ft.Colors.ON_SURFACE_VARIANT)


def _tile(label: str, value: str, detail: str) -> ft.Control:
    return ft.Container(
        ft.Column(
            [
                _dim(label),
                ft.Text(value, size=22, weight=ft.FontWeight.W_700),
                _dim(detail, 12),
            ],
            spacing=2,
            tight=True,
        ),
        col={"xs": 15, "sm": 10, "md": 6},
        padding=ft.Padding.symmetric(horizontal=14, vertical=12),
        bgcolor=ft.Colors.SURFACE_CONTAINER,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        border_radius=CARD_RADIUS,
        data={"stat": label},
    )


def _mode_row(m: ModeStats) -> ft.Control:
    label, icon = MODE_LABELS[m.mode]
    journeys = "1 journey" if m.journeys == 1 else f"{m.journeys} journeys"
    return ft.Container(
        ft.Row(
            [
                ft.Icon(icon, size=20, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Column(
                    [
                        ft.Text(label, size=14, weight=ft.FontWeight.W_600),
                        _dim(f"{journeys} · {number(m.km)} km", 12),
                    ],
                    spacing=0,
                    tight=True,
                    expand=True,
                ),
                ft.Text(f"{weight(m.co2_kg)} CO₂", size=13.5),
            ],
            spacing=12,
        ),
        padding=ft.Padding.symmetric(horizontal=14, vertical=10),
        data={"mode": m.mode},
    )


def _modes(modes: Sequence[ModeStats]) -> ft.Control:
    rows: list[ft.Control] = []
    for i, m in enumerate(modes):
        if i:
            rows.append(ft.Divider(height=1, thickness=1, color=ft.Colors.OUTLINE_VARIANT))
        rows.append(_mode_row(m))
    return ft.Container(
        ft.Column(rows, spacing=0, tight=True),
        bgcolor=ft.Colors.SURFACE_CONTAINER,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        border_radius=12,
    )


def year_choice(
    years: Sequence[int], chosen: int | None, on_year: Callable[[int | None], Any]
) -> ft.Dropdown:
    """The year switcher: the years with trips, most recent first, then "All years"."""

    def changed(e: Any) -> None:
        value = e.control.value
        on_year(None if value in (None, ALL) else int(value))

    return ft.Dropdown(
        value=ALL if chosen is None else str(chosen),
        options=[
            *(ft.DropdownOption(key=str(y), text=str(y)) for y in years),
            ft.DropdownOption(key=ALL, text="All years"),
        ],
        width=170,
        dense=True,
        enable_search=False,
        on_select=changed,
        data={"year_choice": True},
    )


def statistics_page(stats: Summary, choice: ft.Control) -> ft.Control:
    tiles = [
        _tile("Trips", number(stats.trips), "with a journey"),
        _tile("Distance", f"{number(stats.km)} km", "as the crow flies"),
        _tile("CO₂", weight(stats.co2_kg), "estimate"),
        _tile("Nights", number(stats.nights), "in a stay"),
        _tile("Countries", number(len(stats.countries)), " · ".join(stats.countries) or "–"),
    ]
    grid = ft.ResponsiveRow(tiles, columns=30, spacing=10, run_spacing=10)
    body: list[ft.Control] = [choice, grid]
    if stats.modes:
        body += [
            ft.Text(
                "BY MODE", size=11.5, weight=ft.FontWeight.W_700, color=ft.Colors.ON_SURFACE_VARIANT
            ),
            _modes(stats.modes),
        ]
    notes = [NOTE]
    if stats.unknown:
        n = stats.unknown
        notes.append(
            f"{n} journey{'s' if n > 1 else ''} without coordinates: counted, with no distance."
        )
    body += [_dim(note, 12) for note in notes]
    return ft.Container(
        ft.Column(body, spacing=14, scroll=ft.ScrollMode.AUTO, expand=True),
        padding=ft.Padding.symmetric(horizontal=16, vertical=14),
        max_width=MAX_WIDTH,
        expand=True,
        data={"statistics": stats.year or ALL},
    )
