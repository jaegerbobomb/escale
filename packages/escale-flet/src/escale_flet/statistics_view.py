"""The Statistics tab (S037): a year's trips, distance, CO₂, nights and countries."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

import flet as ft

from escale_core.i18n import N_, ngettext, tr
from escale_core.statistics import EMISSIONS, ModeStats, Summary
from escale_flet.timeline import CARD_RADIUS, MAX_WIDTH

ALL = "all"
NARROW_SPACE = chr(0x202F)
"""Between thousands, as in "1 234 km"."""

MODE_LABELS = {
    "flight": (N_("Flights"), ft.Icons.FLIGHT),
    "train": (N_("Trains"), ft.Icons.TRAIN_OUTLINED),
    "bus": (N_("Buses"), ft.Icons.DIRECTIONS_BUS_OUTLINED),
    "boat": (N_("Ferries"), ft.Icons.DIRECTIONS_BOAT_OUTLINED),
    "car": (N_("Car rentals"), ft.Icons.DIRECTIONS_CAR_OUTLINED),
}

NOTE = N_(
    "CO₂ is an estimate per passenger: the distance as the crow flies times an "
    "average per mode (g/km: flight {flight}, train {train}, bus {bus}, ferry "
    "{boat}, car {car}), the figures KDE Itinerary uses."
)
"""Formatted with ``EMISSIONS`` where shown."""


def number(value: float) -> str:
    """``1234.4`` as ``1 234``, with a narrow no-break space."""
    return f"{round(value):,}".replace(",", NARROW_SPACE)


def weight(kg: float) -> str:
    return f"{number(kg / 1000)} t" if kg >= 10_000 else tr("{number} kg").format(number=number(kg))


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
    label = tr(label)
    journeys = ngettext("{n} journey", "{n} journeys", m.journeys).format(n=m.journeys)
    return ft.Container(
        ft.Row(
            [
                ft.Icon(icon, size=20, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Column(
                    [
                        ft.Text(label, size=14, weight=ft.FontWeight.W_600),
                        _dim(
                            tr("{journeys} · {number} km").format(
                                journeys=journeys, number=number(m.km)
                            ),
                            12,
                        ),
                    ],
                    spacing=0,
                    tight=True,
                    expand=True,
                ),
                ft.Text(tr("{weight} CO₂").format(weight=weight(m.co2_kg)), size=13.5),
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
            ft.DropdownOption(key=ALL, text=tr("All years")),
        ],
        width=170,
        dense=True,
        enable_search=False,
        on_select=changed,
        data={"year_choice": True},
    )


def statistics_page(stats: Summary, choice: ft.Control) -> ft.Control:
    tiles = [
        _tile(tr("Trips"), number(stats.trips), tr("with a journey")),
        _tile(
            tr("Distance"),
            tr("{number} km").format(number=number(stats.km)),
            tr("as the crow flies"),
        ),
        _tile(tr("CO₂"), weight(stats.co2_kg), tr("estimate")),
        _tile(tr("Nights"), number(stats.nights), tr("in a stay")),
        _tile(tr("Countries"), number(len(stats.countries)), " · ".join(stats.countries) or "–"),
    ]
    grid = ft.ResponsiveRow(tiles, columns=30, spacing=10, run_spacing=10)
    body: list[ft.Control] = [choice, grid]
    if stats.modes:
        body += [
            ft.Text(
                tr("BY MODE"),
                size=11.5,
                weight=ft.FontWeight.W_700,
                color=ft.Colors.ON_SURFACE_VARIANT,
            ),
            _modes(stats.modes),
        ]
    notes = [tr(NOTE).format(**EMISSIONS)]
    if stats.unknown:
        n = stats.unknown
        notes.append(
            ngettext(
                "{n} journey without coordinates: counted, with no distance.",
                "{n} journeys without coordinates: counted, with no distance.",
                n,
            ).format(n=n)
        )
    body += [_dim(note, 12) for note in notes]
    return ft.Container(
        ft.Column(body, spacing=14, scroll=ft.ScrollMode.AUTO, expand=True),
        padding=ft.Padding.symmetric(horizontal=16, vertical=14),
        max_width=MAX_WIDTH,
        expand=True,
        data={"statistics": stats.year or ALL},
    )
