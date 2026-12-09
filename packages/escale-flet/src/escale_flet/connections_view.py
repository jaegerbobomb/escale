"""The other connections for a train or a bus (S042a): a sheet that lists them.

What is asked, and of whom, is the core's (``escale_core.connections``, ADR-0014): the
sheet only shows ``Alternatives``. Picking one is S042b.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, tzinfo
from typing import Any

import flet as ft

from escale_core.connections import Alternatives, Journey, Query
from escale_core.extraction import ExtractedReservation
from escale_core.importer import parse_datetime
from escale_flet.import_sheet import _sheet
from escale_flet.testing import walk
from escale_flet.timeline import duration

TITLE = "Other connections"
SAID = {
    "off": "Live trains are off in Preferences: nothing was asked.",
    "busy": "Transitous was asked too often: try again in a minute.",
    "offline": "Transitous did not answer: check the network and try again.",
    "not a train": "Only trains and buses can be looked up.",
}
"""What the sheet says instead of journeys, by ``Alternatives.reason``."""
NONE_FOUND = "No other connection found from {after}."
_DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _day(moment: datetime) -> str:
    return f"{_DAYS[moment.weekday()]} {moment.day} {_MONTHS[moment.month - 1]}"


def _dim(text: str) -> ft.Text:
    return ft.Text(text, size=12.5, color=ft.Colors.ON_SURFACE_VARIANT)


def zones(r: ExtractedReservation) -> tuple[tzinfo | None, tzinfo | None]:
    """The booked departure's and arrival's time zones: the rows read in local time."""
    trip = r.raw.get("reservationFor")
    found: list[tzinfo | None] = []
    for key in ("departureTime", "arrivalTime"):
        value = trip.get(key) if isinstance(trip, dict) else None
        moment = parse_datetime(value) if isinstance(value, str) else None
        found.append(moment.tzinfo if moment is not None else None)
    return found[0], found[1] or found[0]


def changes_text(journey: Journey) -> str:
    n = journey.changes
    return "Direct" if n == 0 else f"{n} change" + ("s" if n > 1 else "")


def pickable(journey: Journey) -> bool:
    """A journey with a train or a bus, which can go in the trip (S042b)."""
    return any(r.mode in ("train", "bus") for r in journey.rides)


def journey_row(
    journey: Journey,
    leaves_in: tzinfo | None,
    arrives_in: tzinfo | None,
    today: datetime,
    on_pick: Callable[[Journey], Any] | None = None,
    picked: bool = False,
) -> ft.Control:
    """``Wed 9 Dec · 09:00 → 11:01`` and its length, then the rides and the changes;
    times in the booked stations' time zones. With ``on_pick``, a radio row (S042b)."""
    leaves = journey.departure.astimezone(leaves_in)
    arrives = journey.arrival.astimezone(arrives_in)
    when = f"{leaves:%H:%M} → {arrives:%H:%M}"
    if leaves.date() != today.astimezone(leaves_in).date():
        when = f"{_day(leaves)} · {when}"
    rides = " · ".join(r.name for r in journey.rides)
    choosing = on_pick is not None and pickable(journey)
    text = ft.Column(
        [
            ft.Row(
                [
                    ft.Text(when, weight=ft.FontWeight.W_600, expand=True),
                    _dim(duration(journey.duration)),
                ],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            _dim(f"{rides} · {changes_text(journey)}"),
        ],
        spacing=2,
        tight=True,
        expand=True,
    )
    content: ft.Control = text
    if choosing:
        radio = ft.Icons.RADIO_BUTTON_CHECKED if picked else ft.Icons.RADIO_BUTTON_UNCHECKED
        tone = ft.Colors.PRIMARY if picked else ft.Colors.ON_SURFACE_VARIANT
        content = ft.Row(
            [ft.Icon(radio, size=20, color=tone), text],
            spacing=12,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )
    return ft.Container(
        content,
        padding=ft.Padding.symmetric(horizontal=16, vertical=10),
        bgcolor=ft.Colors.with_opacity(0.08, ft.Colors.PRIMARY) if picked else None,
        on_click=(lambda _: on_pick(journey)) if choosing and on_pick is not None else None,
        data={"journey": journey, "picked": picked},
    )


def journeys_body(
    found: Alternatives,
    query: Query | None,
    leaves_in: tzinfo | None,
    arrives_in: tzinfo | None,
    today: datetime,
    on_pick: Callable[[Journey], Any] | None = None,
    picked: Journey | None = None,
) -> list[ft.Control]:
    """The journeys in a boxed list, or why there are none; with ``on_pick``, one can
    be picked (S042b)."""
    if found.reason is not None:
        return [ft.Text(SAID[found.reason], data={"connections_said": found.reason})]
    if not found.journeys:
        after = query.after.astimezone(leaves_in) if query is not None else today
        return [ft.Text(NONE_FOUND.format(after=f"{after:%H:%M}"), data={"connections_said": None})]
    rows: list[ft.Control] = []
    for i, journey in enumerate(found.journeys):
        if i:
            rows.append(ft.Divider(height=1))
        rows.append(journey_row(journey, leaves_in, arrives_in, today, on_pick, journey == picked))
    return [
        ft.Container(
            ft.Column(rows, spacing=0, tight=True),
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            border_radius=12,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        ),
        _dim("Journeys from Transitous"),
    ]


def asking() -> list[ft.Control]:
    return [
        ft.Row(
            [ft.ProgressRing(width=18, height=18, stroke_width=2), _dim("Asking Transitous…")],
            spacing=12,
            data={"asking": True},
        )
    ]


USE = "Use This Connection"


def connections_sheet(
    query: Query | None,
    on_close: Callable[[Any], Any],
    on_use: Callable[[Any], Any] | None = None,
) -> tuple[ft.BottomSheet, ft.Column, ft.FilledButton | None]:
    """The sheet, still asking, the column its answer goes in and, with ``on_use``,
    "Use This Connection", off until a journey is picked (S042b)."""
    where = [_dim(f"{query.origin.name} → {query.destination.name}")] if query is not None else []
    holder = ft.Column(asking(), spacing=8, tight=True, data={"connections": True})
    use = (
        ft.FilledButton(USE, on_click=on_use, disabled=True, data={"use_connection": True})
        if on_use is not None
        else None
    )
    actions: list[ft.Control] = [ft.TextButton("Close", on_click=on_close)]
    sheet = _sheet(TITLE, [*where, holder], actions + ([use] if use is not None else []))
    # as tall as what it says, up to the whole window: a list of journeys may take more
    # than half of it, a sentence much less
    sheet.scrollable = True
    for c in walk(sheet):
        if isinstance(c, ft.Column) and isinstance(c.data, dict) and c.data.get("sheet_body"):
            c.expand, c.expand_loose = False, False
    return sheet, holder, use
