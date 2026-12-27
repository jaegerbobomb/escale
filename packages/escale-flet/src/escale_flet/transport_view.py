"""A train's, flight's, bus's or boat's detail, as the mockup's "Trajet en train" (S062).

Identity (icon, number, kind or operator), a timeline card with the two times large and
the stations or airports, the seat as chips, the booking's facts as rows, then "Show
Ticket" wide at the bottom with the other actions as rows (ADR-0008).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, tzinfo
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import flet as ft

from escale_core import i18n
from escale_core.extraction import ExtractedReservation, Stop
from escale_core.i18n import N_, tr
from escale_core.outings import PENDING
from escale_core.pass_changes import PassChange
from escale_core.replacement import replaced
from escale_core.transitous import Call
from escale_core.trips import day_only
from escale_flet.import_sheet import headline, travellers
from escale_flet.stay_view import TINT, Action, action_rows, card, fact, facts
from escale_flet.timeline import chip, duration, pass_change_chips

LIVE = N_("Live")
"""What a segment followed live says (S038)."""
PASS_FOLLOWED = N_("Pass updates: newer versions come from the issuer")
"""What a segment whose pass is asked for its newer versions says (S045a)."""
_KINDS = {
    "TrainReservation": (N_("Train"), ft.Icons.TRAIN_OUTLINED),
    "FlightReservation": (N_("Flight"), ft.Icons.FLIGHT),
    "BusReservation": (N_("Bus"), ft.Icons.DIRECTIONS_BUS_OUTLINED),
    "BoatReservation": (N_("Boat"), ft.Icons.DIRECTIONS_BOAT_OUTLINED),
}
_WHERE = {
    "departure": ("departurePlatform", "departureTerminal", "departureGate"),
    "arrival": ("arrivalPlatform", "arrivalTerminal", "arrivalGate"),
}


def _m(value: object) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _text(value: object) -> str | None:
    return value.strip() if isinstance(value, str) and value.strip() else None


def _operator(r: ExtractedReservation) -> str:
    trip = _m(r.raw.get("reservationFor"))
    kind = tr(_KINDS.get(r.type, (N_("Trip"), None))[0])
    name = _text(_m(trip.get("airline")).get("name")) or _text(_m(trip.get("provider")).get("name"))
    return f"{kind} · {name}" if name else kind


def _identity(r: ExtractedReservation, titled: bool) -> ft.Control:
    icon = _KINDS.get(r.type, ("", ft.Icons.EVENT_NOTE_OUTLINED))[1]
    lines: list[ft.Control] = []
    if titled:
        lines.append(ft.Text(headline(r), size=22, weight=ft.FontWeight.W_700))
    lines.append(ft.Text(_operator(r), size=13, color=ft.Colors.ON_SURFACE_VARIANT))
    return ft.Row(
        [
            ft.Container(
                ft.Icon(icon, size=22, color=ft.Colors.PRIMARY),
                width=42,
                height=42,
                border_radius=11,
                bgcolor=TINT,
                alignment=ft.Alignment.CENTER,
            ),
            ft.Column(lines, spacing=2, tight=True, expand=True),
        ],
        spacing=12,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )


def _zone(moment: datetime) -> str:
    """``CEST`` for a named zone, else ``UTC+2`` from the offset."""
    name = moment.tzname()
    offset = moment.utcoffset()
    if name and not name.startswith("UTC") and offset is not None and name != "UTC":
        return name
    if offset is None:
        return ""
    minutes = int(offset.total_seconds() // 60)
    sign = "+" if minutes >= 0 else "-"
    hours, rest = divmod(abs(minutes), 60)
    return f"UTC{sign}{hours}" + (f":{rest:02d}" if rest else "")


def _stop(r: ExtractedReservation, end: str, stop: Stop, zones: bool, last: bool) -> ft.Control:
    trip = _m(r.raw.get("reservationFor"))
    platform, terminal, gate = (_text(trip.get(k)) for k in _WHERE[end])
    where = [
        tr("Platform {platform}").format(platform=platform) if platform else None,
        tr("Terminal {terminal}").format(terminal=terminal) if terminal else None,
        tr("Gate {gate}").format(gate=gate) if gate else None,
    ]
    time_column: list[ft.Control] = []
    if stop.time is not None:
        time_column.append(ft.Text(f"{stop.time:%H:%M}", size=22, weight=ft.FontWeight.W_700))
        if zones:
            time_column.append(
                ft.Text(_zone(stop.time), size=11, color=ft.Colors.ON_SURFACE_VARIANT)
            )
    dot = ft.Container(
        width=11,
        height=11,
        border_radius=6,
        bgcolor=ft.Colors.PRIMARY if last else None,
        border=None if last else ft.Border.all(2.5, ft.Colors.PRIMARY),
        margin=ft.Margin.only(top=8),
    )
    return ft.Row(
        [
            ft.Container(
                ft.Column(
                    time_column,
                    spacing=0,
                    tight=True,
                    horizontal_alignment=ft.CrossAxisAlignment.END,
                ),
                width=64,
            ),
            dot,
            ft.Column(
                [
                    ft.Text(stop.name or stop.code or "", size=15.5, weight=ft.FontWeight.W_700),
                    *(
                        [
                            ft.Text(
                                " · ".join(w for w in where if w),
                                size=12.5,
                                color=ft.Colors.ON_SURFACE_VARIANT,
                            )
                        ]
                        if any(where)
                        else []
                    ),
                ],
                spacing=2,
                tight=True,
                expand=True,
            ),
        ],
        spacing=14,
        vertical_alignment=ft.CrossAxisAlignment.START,
        data={"stop": end},
    )


def _journey(r: ExtractedReservation) -> ft.Control:
    dep, arr = r.departure, r.arrival
    times = [s.time for s in (dep, arr) if s is not None and s.time is not None]
    zones = len(times) == 2 and times[0].utcoffset() != times[1].utcoffset()
    rows: list[ft.Control] = []
    if dep is not None:
        rows.append(_stop(r, "departure", dep, zones, last=False))
    if dep and arr and dep.time and arr.time:
        rows.append(
            ft.Container(
                ft.Row([chip(duration(arr.time - dep.time))]),
                padding=ft.Padding.only(left=64 + 14 + 11 + 14, top=4, bottom=4),
                border=ft.Border.only(left=ft.BorderSide(2, ft.Colors.OUTLINE_VARIANT)),
                margin=ft.Margin.only(left=64 + 14 + 4),
            )
        )
    if arr is not None:
        rows.append(_stop(r, "arrival", arr, zones, last=True))
    return card(ft.Container(ft.Column(rows, spacing=6, tight=True), padding=18))


def _chips(r: ExtractedReservation) -> list[ft.Control]:
    seat = _m(_m(r.raw.get("reservedTicket")).get("ticketedSeat"))
    coach, number = _text(seat.get("seatSection")), _text(seat.get("seatNumber"))
    found: list[ft.Control] = []
    place = " · ".join(
        p
        for p in (
            tr("Coach {coach}").format(coach=coach) if coach else None,
            tr("Seat {number}").format(number=number) if number else None,
        )
        if p
    )
    if place:
        found.append(chip(place))
    seat_class = _text(seat.get("seatingType")) or _text(r.raw.get("airplaneSeatClass"))
    if seat_class:
        found.append(chip(tr("Class {seat_class}").format(seat_class=seat_class)))
    return [ft.Row(found, spacing=8, wrap=True, run_spacing=8)] if found else []


REPLACED_TEXT = N_("Cancelled, replaced by another connection")
PLANNED_TEXT = N_("Planned: no ticket yet")


_LATE = timedelta(minutes=1)


def _zone_of(call: Call) -> tzinfo | None:
    try:
        return ZoneInfo(call.zone) if call.zone else None
    except (ValueError, ZoneInfoNotFoundError):
        return None


def _call(call: Call, zone: tzinfo | None, now: datetime | None) -> ft.Control:
    """One stop between: its time (the booked one struck through and the expected one
    in red when late, as on the timeline), its name, its platform; dimmed once passed."""
    booked, expected = call.at.scheduled, call.at.expected
    zone = _zone_of(call) or zone
    late = booked is not None and expected is not None and abs(expected - booked) >= _LATE
    clock: list[ft.Control] = []
    if booked is not None:
        clock.append(
            ft.Text(
                f"{booked.astimezone(zone):%H:%M}",
                size=14 if not late else 12,
                weight=ft.FontWeight.W_600 if not late else None,
                style=ft.TextStyle(decoration=ft.TextDecoration.LINE_THROUGH) if late else None,
                color=ft.Colors.ON_SURFACE_VARIANT if late else None,
            )
        )
    if expected is not None and (late or booked is None):
        clock.append(
            ft.Text(
                f"{expected.astimezone(zone):%H:%M}",
                size=14,
                weight=ft.FontWeight.W_600,
                color=ft.Colors.ERROR if late else None,
            )
        )
    when = expected or booked
    passed = now is not None and when is not None and when < now
    row = ft.Row(
        [
            ft.Container(ft.Column(clock, spacing=0, tight=True), width=64),
            ft.Text(call.name, size=14.5, expand=True),
            *(
                [chip(tr("Platform {platform}").format(platform=call.at.platform))]
                if call.at.platform
                else []
            ),
        ],
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )
    return ft.Container(
        row,
        padding=ft.Padding.symmetric(horizontal=18, vertical=8),
        opacity=0.5 if passed else 1.0,
        data={"call": call.name, "passed": passed},
    )


def stops_section(
    r: ExtractedReservation, stops: Sequence[Call] | str, now: datetime | None
) -> ft.Control:
    """**Stops** (S085): the stops between the booked departure and arrival, or why
    there are none to show."""
    title = ft.Text(
        tr("Stops"), size=13, weight=ft.FontWeight.W_600, color=ft.Colors.ON_SURFACE_VARIANT
    )
    if isinstance(stops, str):
        said: ft.Control = ft.Container(
            ft.Row([ft.Text(stops, size=13.5, color=ft.Colors.ON_SURFACE_VARIANT, expand=True)]),
            padding=ft.Padding.symmetric(horizontal=18, vertical=14),
            data={"stops_said": stops},
        )
        listed = card(said)
    else:
        zone = r.departure.time.tzinfo if r.departure and r.departure.time else None
        rows: list[ft.Control] = []
        for i, call in enumerate(stops):
            if i:
                rows.append(ft.Divider(height=1, thickness=1, color=ft.Colors.OUTLINE_VARIANT))
            rows.append(_call(call, zone, now))
        listed = card(
            ft.Container(
                ft.Column(rows, spacing=0, tight=True), padding=ft.Padding.symmetric(vertical=4)
            )
        )
    return ft.Column(
        [ft.Container(title, padding=ft.Padding.only(left=4)), listed],
        spacing=6,
        tight=True,
        data={"stops": True},
    )


@dataclass(frozen=True)
class Warned:
    """A warning, and its two ways to be ignored (S084); or the timetable's times, to
    use or not (S090), with ``labels`` and ``kind``."""

    text: str
    for_trip: Action
    always: Action
    labels: tuple[str, str] = (N_("Ignore for This Trip"), N_("Ignore Always"))
    kind: str = "misleading"


def warning_banner(warned: Warned) -> ft.Control:
    """The warning above a flight's or a ferry's facts, with its two "ignore" buttons."""
    return ft.Container(
        ft.Column(
            [
                ft.Row(
                    [
                        ft.Icon(
                            ft.Icons.WARNING_AMBER_ROUNDED
                            if warned.kind == "misleading"
                            else ft.Icons.SCHEDULE,
                            color=ft.Colors.ERROR,
                            size=20,
                        ),
                        ft.Text(warned.text, expand=True),
                    ],
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                ),
                ft.Row(
                    [
                        ft.TextButton(warned.labels[0], on_click=warned.for_trip),
                        ft.TextButton(warned.labels[1], on_click=warned.always),
                    ],
                    alignment=ft.MainAxisAlignment.END,
                    wrap=True,
                ),
            ],
            spacing=4,
            tight=True,
        ),
        padding=ft.Padding.only(left=14, right=8, top=12, bottom=4),
        border_radius=12,
        bgcolor=ft.Colors.with_opacity(0.10, ft.Colors.ERROR),
        data={warned.kind: warned.text},
    )


def transport_body(
    r: ExtractedReservation,
    on_ticket: Action | None,
    secondary: list[tuple[ft.IconData, str, Action]],
    titled: bool = True,
    tracking: str | None = None,
    changed: PassChange | None = None,
    warnings: Sequence[Warned] = (),
    stops: Sequence[Call] | str | None = None,
    now: datetime | None = None,
) -> list[ft.Control]:
    """Everything under the header bar of a transport's detail; ``tracking``: whether it
    is followed live, or why not (S038); ``changed``: what a newer pass moved (S045b);
    ``warnings``: an airport or a port far from the city its name suggests (S084);
    ``stops``: the stops between, or why there are none to show (S085)."""
    body: list[ft.Control] = [_identity(r, titled), _journey(r), *map(warning_banner, warnings)]
    body += _chips(r)
    if stops is not None:
        body.append(stops_section(r, stops, now))
    booking: list[ft.Control] = []
    if changed is not None:
        body.append(pass_change_chips(changed))
        by = (
            tr("Updated by {issuer}").format(issuer=changed.issuer)
            if changed.issuer
            else tr("Updated by the issuer")
        )
        at = changed.at.astimezone()
        booking.append(fact(ft.Icons.UPDATE, by, f"{i18n.day(at)} · {at:%H:%M}"))
    day = day_only(r)
    if day is not None:  # known only by its day (S080)
        known = tr("{long_day} · time not known").format(long_day=i18n.long_day(day))
        booking.append(fact(ft.Icons.EVENT_OUTLINED, tr("Day"), known))
    if tracking is not None:
        icon = (
            ft.Icons.SENSORS if tracking in (tr(LIVE), tr(PASS_FOLLOWED)) else ft.Icons.SENSORS_OFF
        )
        booking.append(fact(icon, tr("Live data"), tracking))
    if replaced(r):  # S042b
        booking.append(fact(ft.Icons.SWAP_HORIZ, tr("Status"), tr(REPLACED_TEXT)))
    elif r.raw.get("reservationStatus") == PENDING:
        booking.append(fact(ft.Icons.SCHEDULE, tr("Status"), tr(PLANNED_TEXT)))
    if r.reference:
        booking.append(
            fact(ft.Icons.CONFIRMATION_NUMBER_OUTLINED, tr("Booking reference"), r.reference)
        )
    names = travellers(r)
    if names:
        booking.append(fact(ft.Icons.PERSON_OUTLINE, tr("Travellers"), ", ".join(names)))
    if booking:
        body.append(facts(booking))
    if on_ticket is not None:
        body.append(
            ft.Row(
                [
                    ft.FilledButton(
                        tr("Show Ticket"),
                        on_click=on_ticket,
                        expand=True,
                        style=ft.ButtonStyle(
                            shape=ft.RoundedRectangleBorder(radius=10),
                            padding=ft.Padding.symmetric(vertical=16),
                        ),
                    )
                ]
            )
        )
    if secondary:
        body.append(action_rows(secondary))
    return body
