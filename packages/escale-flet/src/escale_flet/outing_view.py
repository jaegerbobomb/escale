"""An outing's own header, and a venue booking's (S103).

An outing is one evening out: its page starts with what, when and where, rather than a
trip's title and dates; a booking of it (an event, a table) opened on its own starts the
same way, its ticket's button under it, as libadwaita's status page has its action.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import datetime
from typing import Any

import flet as ft

from escale_core import i18n
from escale_core.extraction import ExtractedReservation
from escale_core.i18n import N_, ngettext, tr
from escale_core.outings import bookings, is_planned
from escale_core.trips import Trip, span
from escale_flet.import_sheet import _KIND, headline
from escale_flet.stay_view import primary
from escale_flet.theme import OUTING
from escale_flet.timeline import chip, icon_of

Action = Callable[[Any], Any]
OnPlace = Callable[[ExtractedReservation], Action | None]

PAST = N_("Past")
NOW = N_("Now")
TONIGHT = N_("Tonight")
TODAY = N_("Today")
TOMORROW = N_("Tomorrow")
ALL_DAY = N_("All day")
DIRECTIONS = N_("Directions")
EVENING = 17
"""From this hour a time today is "tonight"."""

VENUE_TYPES = ("EventReservation", "FoodEstablishmentReservation")
"""Bookings whose detail starts with S103's header: an event, a table."""


def _m(value: object) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def state(start: datetime, end: datetime, now: datetime) -> tuple[str, str]:
    """When it is, from ``now``: its words and its chip's tone. "Past" once over,
    "Now" while on, else "Tonight", "Today", "Tomorrow" or "In 10 days"."""
    if end < now:
        return tr(PAST), "neutral"
    if start <= now:
        return tr(NOW), "accent"
    days = (start.date() - now.date()).days
    if days == 0:
        return tr(TONIGHT if start.hour >= EVENING else TODAY), "outing"
    if days == 1:
        return tr(TOMORROW), "outing"
    return ngettext("In {n} day", "In {n} days", days).format(n=days), "outing"


def hours(trip: Trip) -> str:
    """From the first start to the last end, "19:30 – 23:30"; one time when they are
    the same; "All day" for an outing planned without times (S033)."""
    if all(is_planned(r) for r in trip.reservations):
        return tr(ALL_DAY)
    first, last = trip.start, trip.end
    if first == last:
        return f"{first:%H:%M}"
    return f"{first:%H:%M} – {last:%H:%M}"


def _tile(r: ExtractedReservation, past: bool) -> ft.Control:
    tone = ft.Colors.ON_SURFACE_VARIANT if past else OUTING
    return ft.Container(
        ft.Icon(icon_of(r), size=30, color=tone),
        width=56,
        height=56,
        border_radius=14,
        bgcolor=ft.Colors.with_opacity(0.12, tone),
        alignment=ft.Alignment.CENTER,
        data={"outing_icon": r.type},
    )


def _header(
    r: ExtractedReservation, title: str, lines: list[str], chips: list[ft.Control], past: bool
) -> ft.Control:
    texts: list[ft.Control] = [
        ft.Text(
            title,
            size=24,
            weight=ft.FontWeight.W_700,
            max_lines=3,
            overflow=ft.TextOverflow.ELLIPSIS,
            data={"outing_title": True},
        ),
        *[ft.Text(line, size=14, color=ft.Colors.ON_SURFACE_VARIANT) for line in lines],
    ]
    if chips:
        texts.append(ft.Row(chips, spacing=8, wrap=True, run_spacing=4))
    return ft.Row(
        [_tile(r, past), ft.Column(texts, spacing=3, tight=True, expand=True)],
        spacing=16,
        vertical_alignment=ft.CrossAxisAlignment.START,
        data={"outing_header": True},
    )


def venue_of(r: ExtractedReservation) -> tuple[str, str] | None:
    """A booking's venue and its address: ("Philharmonie de Paris", "221 avenue Jean
    Jaurès, Paris"); ``None`` without a name nor an address."""
    target = _m(r.raw.get("reservationFor"))
    place = _m(target.get("location")) or target
    name = place.get("name")
    postal = _m(place.get("address"))

    def text(key: str) -> str:
        value = postal.get(key)
        return value if isinstance(value, str) else ""

    town = " ".join(t for t in (text("postalCode"), text("addressLocality")) if t)
    address = ", ".join(t for t in (text("streetAddress"), town) if t)
    if not isinstance(name, str) or not name:
        return (address, "") if address else None
    return name, address


def _venue_row(
    r: ExtractedReservation, name: str, address: str, opener: Action | None
) -> ft.Control:
    lines: list[ft.Control] = [ft.Text(name, size=14, weight=ft.FontWeight.W_600)]
    if address:
        lines.append(ft.Text(address, size=13, color=ft.Colors.ON_SURFACE_VARIANT))
    row: list[ft.Control] = [
        ft.Icon(ft.Icons.PLACE_OUTLINED, size=20, color=ft.Colors.ON_SURFACE_VARIANT),
        ft.Column(lines, spacing=1, tight=True, expand=True),
    ]
    if opener is not None:
        row.append(ft.TextButton(tr(DIRECTIONS), on_click=opener, data={"directions": r.reference}))
    return ft.Container(
        ft.Row(row, vertical_alignment=ft.CrossAxisAlignment.CENTER),
        padding=ft.Padding.symmetric(horizontal=16, vertical=10),
        data={"venue": r.reference},
    )


def _places(trip: Trip, on_place: OnPlace | None) -> list[ft.Control]:
    """The outing's venues, each with "Directions" to open it in a map app (S022)."""
    rows: list[ft.Control] = []
    for r in bookings(trip.reservations):
        found = venue_of(r)
        if found is not None:
            rows.append(_venue_row(r, *found, on_place(r) if on_place is not None else None))
    if not rows:
        return []
    listed: list[ft.Control] = []
    for i, row in enumerate(rows):
        if i:
            listed.append(ft.Divider(height=1, thickness=1, color=ft.Colors.OUTLINE_VARIANT))
        listed.append(row)
    return [
        ft.Container(
            ft.Column(listed, spacing=0, tight=True),
            bgcolor=ft.Colors.SURFACE_CONTAINER,
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            border_radius=12,
        )
    ]


def outing_header(trip: Trip, now: datetime, on_place: OnPlace | None = None) -> ft.Control:
    """An outing's page starts here (S103): its icon, name, day in full, hours and when
    it is, then its venues."""
    first = bookings(trip.reservations)[0] if trip.reservations else None
    words, tone = state(trip.start, trip.end, now)
    past = trip.end < now
    if first is None:
        return ft.Container()
    head = _header(
        first,
        trip.name,
        [i18n.day_in_full(trip.start), hours(trip)],
        [chip(tr("Outing"), "neutral" if past else "outing"), chip(words, tone)],
        past,
    )
    return ft.Column([head, *_places(trip, on_place)], spacing=14, data={"outing": True})


def venue_header(
    r: ExtractedReservation, now: datetime, on_ticket: Action | None, narrow: bool
) -> list[ft.Control]:
    """A venue booking's detail starts here (S103): its icon, whole name, day and time,
    and kind; then "Show Ticket", centred, the whole width when ``narrow``."""
    timing = span(r)
    lines: list[str] = []
    past = False
    if timing is not None:
        start, end = timing
        moment = "" if is_planned(r) else f" · {start:%H:%M}"
        lines.append(i18n.day_in_full(start) + moment)
        past = end < now
    kind = _KIND.get(r.type)
    head = _header(r, headline(r), lines, [chip(tr(kind))] if kind else [], past)
    parts: list[ft.Control] = [head]
    if on_ticket is not None:
        button = primary(tr("Show Ticket"), on_ticket)
        if narrow:
            button.expand = True
            parts.append(ft.Row([button], data={"ticket_row": True}))
        else:
            parts.append(
                ft.Row([button], alignment=ft.MainAxisAlignment.CENTER, data={"ticket_row": True})
            )
    return parts
