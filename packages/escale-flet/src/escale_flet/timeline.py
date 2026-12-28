"""The current trip as a timeline (S010b; look from the mockup "Voyage en cours", S020).

The next segment is an accented card with a "NEXT" band; the others sit in boxed lists
(rounded blocks with 1 px separators), as in libadwaita. Each segment carries
``data={"segment": <reference>, "next": <bool>}`` for tests and later stories.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from datetime import datetime, timedelta
from typing import Any

import flet as ft

from escale_core import i18n
from escale_core.batches import batch_of, firsts
from escale_core.clocks import ClockChange, clock_changes
from escale_core.countries import BorderCrossing, Country, border_crossings
from escale_core.extraction import ExtractedReservation
from escale_core.i18n import N_, ngettext, tr
from escale_core.importer import parse_datetime
from escale_core.outings import PENDING, bookings, is_planned, is_planned_trip
from escale_core.pass_changes import PassChange
from escale_core.replacement import replaced
from escale_core.stays import cancelled, manage_link
from escale_core.tickets import ticket_of
from escale_core.transfers import Transfer
from escale_core.transitous import Live
from escale_core.transitous import Stop as LiveStop
from escale_core.travellers import same_people
from escale_core.trips import Trip, span
from escale_core.weather import DayWeather
from escale_flet.import_sheet import headline, travellers
from escale_flet.theme import ON_OUTING_BAND, OUTING, OUTING_BAND

_TRANSPORT = {"TrainReservation", "FlightReservation", "BusReservation", "BoatReservation"}
_PLANNED = {"TrainReservation", "BusReservation"}
"""What a journey planner can replace (S042a)."""
MAX_WIDTH = 720

CARD_RADIUS = 14
LIST_RADIUS = 12
CONNECTION_MAX = timedelta(hours=6)
"""Two legs closer than this, arriving and leaving at the same place, are a connection."""

_ICONS = {
    "TrainReservation": ft.Icons.TRAIN_OUTLINED,
    "FlightReservation": ft.Icons.FLIGHT,
    "BusReservation": ft.Icons.DIRECTIONS_BUS_OUTLINED,
    "BoatReservation": ft.Icons.DIRECTIONS_BOAT_OUTLINED,
    "LodgingReservation": ft.Icons.HOTEL_OUTLINED,
    "FoodEstablishmentReservation": ft.Icons.RESTAURANT_OUTLINED,
    "EventReservation": ft.Icons.LOCAL_ACTIVITY_OUTLINED,
    "RentalCarReservation": ft.Icons.DIRECTIONS_CAR_OUTLINED,
}
RENTAL = "RentalCarReservation"


def icon_of(r: ExtractedReservation) -> ft.IconData:
    """A booking's icon by its kind; a suitcase for a trip planned by hand (S074)."""
    if is_planned_trip(r):
        return ft.Icons.LUGGAGE_OUTLINED
    return _ICONS.get(r.type, ft.Icons.EVENT_NOTE_OUTLINED)


LODGING = "LodgingReservation"
PARTS = {
    "pickup": ("pickupTime", N_("Rental Car Pick-up")),
    "dropoff": ("dropoffTime", N_("Rental Car Drop-off")),
    "checkout": ("checkoutTime", N_("Check-out")),
}
"""A rental car is two timeline elements, as in KDE Itinerary (S031b); a stay is its
card at check-in and a check-out element (S072)."""
_LATER_PARTS = ("dropoff", "checkout")
"""Parts that come after the booking's card: no jump, no weather, a ref of their own."""

OnTicket = Callable[[ExtractedReservation], Any]
OnLink = Callable[[str], Any]
"""Hands a link to the system (a booking's "manage" page)."""


def _m(value: object) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


# --- text helpers ---


def date_range(start: datetime, end: datetime) -> str:
    """``8–10 Jul 2026``, ``30 Jun – 2 Jul 2026``, ``8 Jul 2026``."""
    return i18n.date_range(start, end)


def duration(delta: timedelta) -> str:
    minutes = int(delta.total_seconds() // 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours} h {minutes:02d}" if hours else tr("{minutes} min").format(minutes=minutes)


_IN = {
    "leaves": N_("leaves in {wait}"),
    "drop-off": N_("drop-off in {wait}"),
    "check-out": N_("check-out in {wait}"),
    "check-in": N_("check-in in {wait}"),
    "starts": N_("starts in {wait}"),
}
"""The next segment's band: what comes, and in how long (S002)."""


def wait_text(delta: timedelta) -> str:
    """How long until the next segment: ``40 min``, ``3 h 05``, ``1 day 2 h``,
    ``11 days``; a wait of a day or more counts in days, the hours only within 3 days."""
    if delta < timedelta(days=1):
        return duration(delta)
    days, rest = divmod(int(delta.total_seconds()) // 3600, 24)
    text = ngettext("{n} day", "{n} days", days).format(n=days)
    return f"{text} {rest} h" if rest and days < 3 else text


def _day(moment: datetime) -> str:
    return i18n.day(moment)


def day_label(moment: datetime) -> str:
    """``Fri 2 Jul``."""
    return _day(moment)


def initials(name: str) -> str:
    parts = [p for p in name.replace("-", " ").split() if p]
    return "".join(p[0] for p in parts[:2]).upper() or "?"


# --- small widgets (libadwaita-like) ---


def _dim(text: str, size: float = 12.5) -> ft.Text:
    return ft.Text(text, size=size, color=ft.Colors.ON_SURFACE_VARIANT)


def _strong(text: str, size: float = 15) -> ft.Text:
    return ft.Text(text, size=size, weight=ft.FontWeight.W_700)


def chip(text: str, tone: str = "neutral") -> ft.Control:
    """A pill badge: neutral, success (confirmed, on time), accent, error (cancelled) or
    outing (S032)."""
    colours = {
        "error": (ft.Colors.with_opacity(0.15, ft.Colors.ERROR), ft.Colors.ERROR),
        "neutral": (ft.Colors.with_opacity(0.07, ft.Colors.ON_SURFACE), ft.Colors.ON_SURFACE),
        "success": (ft.Colors.with_opacity(0.15, ft.Colors.TERTIARY), ft.Colors.TERTIARY),
        "accent": (ft.Colors.with_opacity(0.15, ft.Colors.PRIMARY), ft.Colors.PRIMARY),
        "outing": (ft.Colors.with_opacity(0.15, OUTING), OUTING),
    }
    bg, fg = colours[tone]
    return ft.Container(
        ft.Text(text, size=12, weight=ft.FontWeight.W_700, color=fg),
        bgcolor=bg,
        padding=ft.Padding.symmetric(horizontal=10, vertical=4),
        border_radius=12,
        data={"chip": text},
    )


def _chips(items: Sequence[ft.Control]) -> ft.Control:
    return ft.Row(list(items), spacing=7, wrap=True, run_spacing=7)


def _avatar(name: str, index: int) -> ft.Control:
    return ft.Container(
        ft.Text(initials(name), size=12, weight=ft.FontWeight.W_700, color=ft.Colors.ON_PRIMARY),
        width=30,
        height=30,
        border_radius=15,
        bgcolor=ft.Colors.PRIMARY,
        alignment=ft.Alignment.CENTER,
        border=ft.Border.all(2, ft.Colors.SURFACE),
        tooltip=name,
        margin=ft.Margin.only(left=0 if index == 0 else -8),
        data={"avatar": name},
    )


# --- segment rows ---


_LATE = timedelta(minutes=1)
"""A gap from the timetable this large shows as a delay (S040b)."""


def _stop(
    time: datetime | None, name: str | None, platform: str | None, live: LiveStop | None = None
) -> ft.Control:
    """A departure or an arrival; with live data (S040b): a delay as the booked time
    struck through and the expected one in red, a platform Transitous moved as changed."""
    expected = live.expected if live is not None else None
    late = time is not None and expected is not None and abs(expected - time) >= _LATE
    clock: ft.Control = ft.Text(
        f"{time:%H:%M}" if time else "--:--", size=26, weight=ft.FontWeight.W_700
    )
    if late and time is not None and expected is not None:
        clock = ft.Column(
            [
                ft.Text(
                    f"{time:%H:%M}",
                    size=13,
                    style=ft.TextStyle(decoration=ft.TextDecoration.LINE_THROUGH),
                    color=ft.Colors.ON_SURFACE_VARIANT,
                    data={"scheduled": True},
                ),
                ft.Text(
                    f"{expected.astimezone(time.tzinfo):%H:%M}",
                    size=26,
                    weight=ft.FontWeight.W_700,
                    color=ft.Colors.ERROR,
                    data={"expected": True},
                ),
            ],
            spacing=0,
            tight=True,
        )
    moved = live.platform if live is not None and live.platform else None
    badges: list[ft.Control] = []
    if moved and platform and moved != platform:
        badges.append(chip(tr("Platform {moved}").format(moved=moved), "error"))
        badges[-1].data = {"platform_changed": moved}
    elif moved or platform:
        badges.append(chip(tr("Platform {value}").format(value=moved or platform)))
    return ft.Row(
        [
            ft.Container(clock, width=86),
            ft.Text(name or "?", size=15, expand=True),
            *badges,
        ],
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )


def _transport(
    r: ExtractedReservation, live: Live | None = None, party: int = 1
) -> list[ft.Control]:
    trip = _m(r.raw.get("reservationFor"))
    dep_platform = trip.get("departurePlatform")
    arr_platform = trip.get("arrivalPlatform")
    lines: list[ft.Control] = [
        _stop(
            r.departure.time if r.departure else None,
            r.departure.name if r.departure else None,
            dep_platform if isinstance(dep_platform, str) else None,
            live.departure if live is not None else None,
        ),
        ft.Container(width=2, height=14, bgcolor=ft.Colors.OUTLINE, margin=ft.Margin.only(left=26)),
        _stop(
            r.arrival.time if r.arrival else None,
            r.arrival.name if r.arrival else None,
            arr_platform if isinstance(arr_platform, str) else None,
            live.arrival if live is not None else None,
        ),
    ]
    facts: list[ft.Control] = []
    if r.raw.get("reservationStatus") == PENDING:  # S042b: a connection picked, no ticket
        facts.append(chip(tr("Planned"), "accent"))
    if party > 1:  # S005a: everyone on this train, on one card
        facts.append(chip(ngettext("{n} traveller", "{n} travellers", party).format(n=party)))
        facts[-1].data = {"party": party}
    seat = _m(_m(r.raw.get("reservedTicket")).get("ticketedSeat"))
    coach, number, seat_class = (
        seat.get("seatSection"),
        seat.get("seatNumber"),
        seat.get("seatingType"),
    )
    if isinstance(coach, str) and isinstance(number, str):
        facts.append(chip(tr("Coach {coach} · Seat {number}").format(coach=coach, number=number)))
    if isinstance(seat_class, str):
        facts.append(chip(tr("Class {seat_class}").format(seat_class=seat_class)))
    if r.departure and r.arrival and r.departure.time and r.arrival.time:
        facts.append(_dim(duration(r.arrival.time - r.departure.time), 13))
    if facts:
        lines.append(ft.Container(_chips(facts), margin=ft.Margin.only(top=6)))
    return lines


def _confirmed(r: ExtractedReservation) -> bool:
    status = r.raw.get("reservationStatus")
    return isinstance(status, str) and status.endswith("ReservationConfirmed")


def _lodging(r: ExtractedReservation, start: datetime, end: datetime) -> list[ft.Control]:
    place = _m(r.raw.get("reservationFor"))
    street = _m(place.get("address")).get("streetAddress")
    nights = max((end.date() - start.date()).days, 1)
    badges = [chip(ngettext("{n} night", "{n} nights", nights).format(n=nights))]
    if _confirmed(r):
        badges.append(chip(tr("Confirmed"), "success"))
    return [
        *([_dim(street)] if isinstance(street, str) else []),
        ft.Container(_chips(badges), margin=ft.Margin.only(top=4)),
        ft.Row(
            [
                ft.Column(
                    [_dim(tr("Check-in")), ft.Text(f"{_day(start)} · {start:%H:%M}")],
                    spacing=1,
                    expand=True,
                ),
                ft.Column(
                    [_dim(tr("Check-out")), ft.Text(f"{_day(end)} · {end:%H:%M}")],
                    spacing=1,
                    expand=True,
                ),
            ],
        ),
    ]


def moment_text(r: ExtractedReservation, start: datetime) -> str:
    """``Thu 9 Jul · 11:00``; a planned outing has no time (S033), a planned trip says its
    days (S074)."""
    if not is_planned(r):
        return f"{_day(start)} · {start:%H:%M}"
    timing = span(r)
    last = timing[1] if timing is not None else start
    if last.date() != start.date():
        return tr("{day} to {day2} · planned").format(day=_day(start), day2=_day(last))
    return tr("{day} · planned, all day").format(day=_day(start))


def _other(r: ExtractedReservation, start: datetime) -> list[ft.Control]:
    """Time, then where: the venue unless it is the title already, and its street."""
    target = _m(r.raw.get("reservationFor"))
    location = _m(target.get("location")) or target
    name, street = location.get("name"), _m(location.get("address")).get("streetAddress")
    where = [w for w in (name, street) if isinstance(w, str) and w and w != _title(r)]
    return [
        ft.Text(moment_text(r, start)),
        *([_dim(" · ".join(where))] if where else []),
    ]


def _when(r: ExtractedReservation, part: str | None) -> tuple[datetime, datetime] | None:
    """When a timeline element is: a rental car's pick-up or drop-off, else the booking."""
    if part is not None:
        moment = parse_datetime(r.raw.get(PARTS[part][0]))
        return (moment, moment) if moment is not None else None
    return span(r)


def _title(r: ExtractedReservation, part: str | None = None) -> str:
    if part == "checkout":
        return f"{tr(PARTS[part][1])} · {_title(r)}"
    if part is not None:
        return tr(PARTS[part][1])
    if r.type == "LodgingReservation":
        name = _m(r.raw.get("reservationFor")).get("name")
        if isinstance(name, str):
            return name
    return headline(r)


_TICKETED = _TRANSPORT | {"EventReservation"}
"""Bookings whose kept document is the ticket itself (an e-ticket)."""


def has_ticket(r: ExtractedReservation) -> bool:
    """Something to show at a gate (S015): a barcode, or the kept document of a transport
    or an event. A stay's or a table's document is a booking, not a ticket."""
    if ticket_of(r).barcode is not None:
        return True
    return r.type in _TICKETED and bool(r.subject_of)


def _place_line(place: object) -> str:
    place = _m(place)
    town = _m(place.get("address")).get("addressLocality")
    names = [n for n in (place.get("name"), town) if isinstance(n, str) and n]
    return " · ".join(dict.fromkeys(names))


def _rental_body(r: ExtractedReservation, part: str, now: datetime) -> ft.Control:
    """A rental car's pick-up or drop-off, as KDE Itinerary's ``CarRentalDelegate``."""
    at, _ = _when(r, part) or (now, now)
    place = r.raw.get("pickupLocation" if part == "pickup" else "dropoffLocation")
    car = _m(r.raw.get("reservationFor"))
    company = _m(car.get("rentalCompany")).get("name")
    lines: list[ft.Control] = [
        ft.Row(
            [
                ft.Icon(_ICONS[RENTAL], size=20, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Container(_strong(_title(r, part)), expand=True),
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        ft.Text(f"{_day(at)} · {at:%H:%M}"),
    ]
    where = _place_line(place)
    if where:
        lines.append(_dim(where))
    dropoff = parse_datetime(r.raw.get("dropoffTime"))
    if part == "pickup" and dropoff is not None:
        lines.append(
            _dim(
                tr("Drop-off: {day} · {dropoff}").format(
                    day=_day(dropoff), dropoff=f"{dropoff:%H:%M}"
                )
            )
        )
    facts = [n for n in (car.get("name"), company) if isinstance(n, str) and n]
    if facts:
        lines.append(ft.Container(_chips([chip(" · ".join(facts))]), margin=ft.Margin.only(top=4)))
    return ft.Column(lines, spacing=4, tight=True)


def _checkout_body(r: ExtractedReservation, now: datetime) -> ft.Control:
    """A stay's check-out (S072): when, and where to hand the keys back."""
    at, _ = _when(r, "checkout") or (now, now)
    lines: list[ft.Control] = [
        ft.Row(
            [
                ft.Icon(_ICONS[LODGING], size=20, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Container(_strong(_title(r, "checkout")), expand=True),
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        ft.Text(f"{_day(at)} · {at:%H:%M}"),
    ]
    where = _place_line(r.raw.get("reservationFor"))
    if where:
        lines.append(_dim(where))
    return ft.Column(lines, spacing=4, tight=True)


def _segment_body(
    r: ExtractedReservation,
    now: datetime,
    on_ticket: OnTicket | None,
    part: str | None = None,
    live: Live | None = None,
    party: int = 1,
) -> ft.Control:
    if part == "checkout":
        return _checkout_body(r, now)
    if part is not None:
        return _rental_body(r, part, now)
    start, end = span(r) or (now, now)
    title_row: list[ft.Control] = [
        ft.Icon(
            icon_of(r),
            size=20,
            color=ft.Colors.ON_SURFACE_VARIANT,
        ),
        ft.Container(_strong(_title(r)), expand=True),
    ]
    if on_ticket is not None and has_ticket(r):
        title_row.append(
            ft.TextButton(
                tr("Ticket"),
                icon=ft.Icons.CONFIRMATION_NUMBER_OUTLINED,
                on_click=lambda _: on_ticket(r),
            )
        )
    lines: list[ft.Control] = [ft.Row(title_row, vertical_alignment=ft.CrossAxisAlignment.CENTER)]
    if r.type in _TRANSPORT:
        lines += _transport(r, live, party)
    elif r.type == "LodgingReservation":
        lines += _lodging(r, start, end)
    else:
        lines += _other(r, start)
    return ft.Column(lines, spacing=4, tight=True)


def pass_change_chips(change: PassChange) -> ft.Control:
    """``Gate K32 → K40``, one chip per field a newer pass moved (S045b)."""
    return ft.Row(
        [
            ft.Container(chip(c.text(), "error"), data={"pass_changed": c.label})
            for c in change.changes
        ],
        wrap=True,
        spacing=6,
        run_spacing=6,
    )


def segment_ref(r: ExtractedReservation) -> str:
    return r.reference or headline(r)


def density(
    r: ExtractedReservation, now: datetime, part: str | None = None, live: Live | None = None
) -> str:
    """``compact`` once the segment is over or replaced (S042b), ``disruption`` when it
    is cancelled, by the
    booking or by the operator in Transitous (S040b), else ``detailed`` (S010c)."""
    timing = _when(r, part)
    ends = timing[1] if timing is not None else None
    late = live.arrival.expected if live is not None and live.arrival is not None else None
    if ends is not None and late is not None and part is None and late > ends:
        ends = late  # S093: a late train is not over before it arrives
    if (ends is not None and ends < now) or replaced(r):  # S042b: settled
        return "compact"
    gone = cancelled(r) or (live is not None and live.cancelled)
    return "disruption" if gone else "detailed"


def _compact_body(
    r: ExtractedReservation, now: datetime, part: str | None = None, live: Live | None = None
) -> ft.Control:
    """``live``: what Transitous last said of a train that is over (S093): its delay."""
    start, _ = _when(r, part) or (now, now)
    row: list[ft.Control] = [
        ft.Icon(
            icon_of(r),
            size=18,
            color=ft.Colors.ON_SURFACE_VARIANT,
        ),
        ft.Text(
            _title(r, part),
            size=14,
            weight=ft.FontWeight.W_600,
            expand=True,
            max_lines=1,
            overflow=ft.TextOverflow.ELLIPSIS,
            # S042b: struck out, as KDE Itinerary strikes out a cancelled booking
            style=ft.TextStyle(decoration=ft.TextDecoration.LINE_THROUGH) if replaced(r) else None,
        ),
    ]
    if replaced(r):
        row.append(chip(tr("Replaced")))
    elif cancelled(r) or (live is not None and live.cancelled):
        row.append(chip(tr("Cancelled"), "error"))
    elif live is not None and live.arrival is not None and live.arrival.delay is not None:
        minutes = round(live.arrival.delay.total_seconds() / 60)
        if minutes > 0:  # S093: how late it arrived
            row.append(chip(tr("{minutes} min late").format(minutes=minutes), "error"))
            row[-1].data = {"late": minutes}
    row.append(_dim(moment_text(r, start), 12.5))
    return ft.Row(row, spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER)


def _recovery(
    r: ExtractedReservation, on_link: OnLink | None, on_connections: OnTicket | None = None
) -> list[ft.Control]:
    """What can be done about a cancelled booking: look for another connection (S042a,
    trains and buses) and manage it on the seller's site."""
    buttons: list[ft.Control] = []
    if on_connections is not None and r.type in _PLANNED:

        async def find(_: Any) -> None:
            await on_connections(r)

        buttons.append(ft.FilledButton(tr("Find another connection…"), on_click=find))
    link = manage_link(r)
    if on_link is not None and link is not None:

        async def manage(_: Any) -> None:
            await on_link(link.url)

        label = tr("Manage booking on {site}").format(site=link.site)
        buttons.append(
            ft.OutlinedButton(label, on_click=manage)
            if buttons
            else ft.FilledButton(label, on_click=manage)
        )
    return [ft.Row(buttons, wrap=True)] if buttons else []


_WEATHER_ICONS = (
    ("thunder", ft.Icons.THUNDERSTORM),
    ("snow", ft.Icons.AC_UNIT),
    ("sleet", ft.Icons.AC_UNIT),
    ("rain", ft.Icons.UMBRELLA),
    ("fog", ft.Icons.FOGGY),
    ("partlycloudy", ft.Icons.FILTER_DRAMA),
    ("fair", ft.Icons.FILTER_DRAMA),
    ("cloudy", ft.Icons.CLOUD_OUTLINED),
    ("clearsky_night", ft.Icons.BEDTIME),
    ("clearsky", ft.Icons.WB_SUNNY),
)
"""MET Norway's symbol codes, by the first word found in them, to an icon."""


def weather_chip(ref: str, weather: DayWeather) -> ft.Control:
    """The day's weather on a card (S051): an icon and its temperatures."""
    code = weather.symbol or ""
    icon = next((i for word, i in _WEATHER_ICONS if word in code), ft.Icons.THERMOSTAT)
    return ft.Container(
        ft.Row(
            [
                ft.Icon(icon, size=15, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Text(weather.text, size=12, weight=ft.FontWeight.W_700),
            ],
            spacing=5,
            tight=True,
        ),
        bgcolor=ft.Colors.with_opacity(0.07, ft.Colors.ON_SURFACE),
        padding=ft.Padding.symmetric(horizontal=10, vertical=4),
        border_radius=12,
        data={"weather": ref, "text": weather.text},
        tooltip=tr("Forecast from MET Norway"),
    )


def _accented(
    band: str, band_colour: str, on_band: str, body: ft.Control, tint: str | None
) -> ft.Control:
    """A card that stands out: a full-width band over the body, a 2 px border."""
    return ft.Column(
        [
            ft.Container(
                ft.Text(band, size=12, weight=ft.FontWeight.W_700, color=on_band),
                bgcolor=band_colour,
                padding=ft.Padding.symmetric(horizontal=16, vertical=7),
            ),
            ft.Container(body, padding=16, bgcolor=tint),
        ],
        spacing=0,
        tight=True,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )


def segment_card(
    r: ExtractedReservation,
    now: datetime,
    is_next: bool,
    on_ticket: OnTicket | None = None,
    on_open: OnTicket | None = None,
    highlighted: bool = False,
    on_link: OnLink | None = None,
    part: str | None = None,
    outing: bool = False,
    weather: DayWeather | None = None,
    live: Live | None = None,
    changed: PassChange | None = None,
    on_connections: OnTicket | None = None,
    warning: str | None = None,
    party: int = 1,
) -> ft.Control:
    """One segment in one of three densities (S010c): a one-line row once it is over, the
    accented "next" card, a cancelled booking's card with what can be done about it, or a
    row of a boxed list. A click opens its detail (S011); ``highlighted`` marks the card
    the user jumped or came back to. ``part``: a rental car's pick-up or drop-off;
    ``outing``: the card is in an outing, in the outings' purple rather than blue (S032)."""
    kind = density(r, now, part, live)
    ref = segment_ref(r) + (f"#{part}" if part in _LATER_PARTS else "")
    data = {"segment": ref, "next": is_next, "highlighted": highlighted, "density": kind}
    click = (lambda _: on_open(r)) if on_open is not None else None
    tone = OUTING if outing else ft.Colors.PRIMARY
    tint = ft.Colors.with_opacity(0.10, tone) if highlighted else None
    key = ft.ScrollKey(ref)  # type: ignore[call-arg]  # dataclass field, stubs disagree
    if kind == "compact":
        return ft.Container(
            _compact_body(r, now, part, live),
            padding=ft.Padding.symmetric(horizontal=16, vertical=10),
            bgcolor=tint,
            key=key,
            on_click=click,
            data=data,
        )
    body = _segment_body(r, now, on_ticket, part, live, party)
    if weather is not None:  # S051
        body = ft.Column([body, ft.Row([weather_chip(ref, weather)])], spacing=8, tight=True)
    if changed is not None:  # S045b: what a newer pass moved, until the detail is opened
        body = ft.Column([body, pass_change_chips(changed)], spacing=8, tight=True)
    if warning is not None:  # S084: an airport far from the city in its name
        tag = ft.Container(chip(warning, "error"), data={"misleading": warning})
        body = ft.Column([body, ft.Row([tag], wrap=True)], spacing=8, tight=True)
    content: ft.Control
    if kind == "disruption":
        said: list[ft.Control] = []
        if live is not None and live.cancelled and not cancelled(r):  # S040b
            said.append(
                ft.Text(
                    tr("Cancelled by the operator (Transitous)"),
                    color=ft.Colors.ERROR,
                    weight=ft.FontWeight.W_600,
                )
            )
        content = ft.Column(
            [body, *said, *_recovery(r, on_link, on_connections)], spacing=12, tight=True
        )
        accent, on_accent = ft.Colors.ERROR, ft.Colors.ON_ERROR
        band = tr("CANCELLED")
    elif is_next:
        content = body
        accent, on_accent = (
            (OUTING_BAND, ON_OUTING_BAND) if outing else (ft.Colors.PRIMARY, ft.Colors.ON_PRIMARY)
        )
        start, _ = _when(r, part) or (now, now)
        if part is None and live is not None and live.departure and live.departure.expected:
            start = live.departure.expected  # a delayed train leaves later (S040b)
        wait = start - now
        # a journey leaves; anything else (a stay, an event, a table) starts (S020)
        verb = (
            "leaves"
            if r.type in _TRANSPORT
            else {"dropoff": "drop-off", "checkout": "check-out"}.get(part or "")
            or ("check-in" if r.type == LODGING else "starts")
        )
        band = tr("NEXT · ") + (
            tr(_IN[verb]).format(wait=wait_text(wait)) if wait > timedelta(0) else tr("now")
        )
    else:
        return ft.Container(
            body,
            padding=ft.Padding.symmetric(horizontal=16, vertical=14),
            bgcolor=tint,
            key=key,
            on_click=click,
            data=data,
        )
    return ft.Container(
        _accented(band, accent, on_accent, content, tint),
        bgcolor=ft.Colors.SURFACE_CONTAINER,
        border=ft.Border.all(2, accent),
        border_radius=CARD_RADIUS,
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        shadow=ft.BoxShadow(
            blur_radius=20,
            offset=ft.Offset(0, 6),
            color=ft.Colors.with_opacity(0.18, accent),
        ),
        key=key,
        on_click=click,
        data=data,
    )


def _boxed(rows: Sequence[ft.Control]) -> ft.Control:
    """libadwaita's ``.boxed-list``: one rounded block, rows split by 1 px lines."""
    items: list[ft.Control] = []
    for i, row in enumerate(rows):
        if i:
            items.append(ft.Divider(height=1, thickness=1, color=ft.Colors.OUTLINE_VARIANT))
        items.append(row)
    return ft.Container(
        ft.Column(items, spacing=0, tight=True),
        bgcolor=ft.Colors.SURFACE_CONTAINER,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        border_radius=LIST_RADIUS,
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
    )


def connection(previous: ExtractedReservation, following: ExtractedReservation) -> str | None:
    """``Connection of 20 min at Bruxelles-Midi`` between two legs, if they connect."""
    if previous.type not in _TRANSPORT or following.type not in _TRANSPORT:
        return None
    if not (
        previous.arrival
        and following.departure
        and previous.arrival.time
        and following.departure.time
    ):
        return None
    if previous.arrival.name != following.departure.name:
        return None
    gap = following.departure.time - previous.arrival.time
    if gap < timedelta(0) or gap > CONNECTION_MAX:
        return None
    return tr("Connection of {duration} at {name}").format(
        duration=duration(gap), name=previous.arrival.name
    )


def _connection_row(text: str) -> ft.Control:
    return ft.Container(
        ft.Row(
            [
                ft.Icon(
                    ft.Icons.TRANSFER_WITHIN_A_STATION, size=18, color=ft.Colors.ON_SURFACE_VARIANT
                ),
                _dim(text, 13),
            ],
            spacing=9,
        ),
        padding=ft.Padding.symmetric(horizontal=16, vertical=4),
        data={"connection": text},
    )


def _clock_row(change: ClockChange) -> ft.Control:
    """A clock change between the cards (S050): another time zone, or DST."""
    icon = ft.Icons.PUBLIC if change.kind == "zone" else ft.Icons.SCHEDULE
    return ft.Container(
        ft.Row(
            [
                ft.Icon(icon, size=18, color=ft.Colors.TERTIARY),
                ft.Text(change.text, size=13, weight=ft.FontWeight.W_600),
            ],
            spacing=9,
        ),
        padding=ft.Padding.symmetric(horizontal=16, vertical=4),
        data={"clock_change": change.text},
    )


_FACT_ICONS = {
    "Currency": ft.Icons.PAYMENTS_OUTLINED,
    "Plugs": ft.Icons.POWER_OUTLINED,
    "Traffic": ft.Icons.DIRECTIONS_CAR_OUTLINED,
}


def _border_card(crossing: BorderCrossing) -> ft.Control:
    """Where the trip enters another country (S049a): what changes there."""
    lines: list[ft.Control] = [
        ft.Row(
            [
                ft.Icon(ft.Icons.FLAG_OUTLINED, size=18, color=ft.Colors.SECONDARY),
                ft.Text(crossing.title, size=14, weight=ft.FontWeight.W_700),
            ],
            spacing=9,
        )
    ]
    for fact in crossing.facts:
        icon = _FACT_ICONS.get(fact.split(" ", 1)[0].rstrip(":"), ft.Icons.INFO_OUTLINE)
        lines.append(
            ft.Row(
                [ft.Icon(icon, size=16, color=ft.Colors.ON_SURFACE_VARIANT), _dim(fact, 13)],
                spacing=9,
            )
        )
    return ft.Container(
        ft.Column(lines, spacing=6, tight=True),
        bgcolor=ft.Colors.SURFACE_CONTAINER,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        border_radius=LIST_RADIUS,
        padding=ft.Padding.symmetric(horizontal=16, vertical=12),
        data={"border": crossing.title},
    )


_KINDS = {
    "metro": N_("Metro"),
    "tram": N_("Tram"),
    "bus": N_("Bus"),
    "ferry": N_("Ferry"),
    "train": N_("Train"),
}
"""A town line's kind, said before its name: "Metro 1" (S043d)."""
OnTransfer = Callable[[Transfer], Any]


def _lines(t: Transfer) -> str:
    """ "Walk 4 min · Metro 1 · Walk 2 min"."""
    said: list[str] = []
    for ride in t.journey.rides if t.journey is not None else ():
        if ride.mode == "walk":
            minutes = round((ride.destination.at - ride.origin.at).total_seconds() / 60)
            said.append(tr("Walk {minutes} min").format(minutes=max(minutes, 1)))
        else:
            kind = tr(_KINDS.get(ride.kind, N_("Train")))
            said.append(f"{kind} {ride.name}" if len(ride.name) <= 4 else ride.name)
    return " · ".join(said)


def _transfer_card(t: Transfer, on_get_there: OnTransfer | None) -> ft.Control:
    """The way from home to the trip's first station, or from its last one home (S043d),
    or between two of its places (S043e): when to leave, how long, the lines; else why
    not; "Get There" in either case."""
    kind = t.end.kind
    titles = {"from_home": tr("From home"), "home": tr("Home")}
    origin = t.end.origin.name if t.end.origin is not None else ""
    title = titles.get(kind) or f"{origin} → {t.end.station.name}"  # S043e
    icon = ft.Icons.HOME_OUTLINED if kind in titles else ft.Icons.DIRECTIONS_OUTLINED
    lines: list[ft.Control] = [
        ft.Row(
            [
                ft.Icon(icon, size=18, color=ft.Colors.SECONDARY),
                ft.Text(title, size=14, weight=ft.FontWeight.W_700, expand=True),
            ],
            spacing=9,
        )
    ]
    j = t.journey
    if j is not None:
        leave = j.departure.astimezone(t.end.at.tzinfo)
        lines.append(
            ft.Text(
                tr("Leave at {time} · {length}").format(
                    time=f"{leave:%H:%M}", length=duration(j.duration)
                ),
                size=14,
            )
        )
        lines.append(_dim(_lines(t), 13))
    elif t.reason in ("busy", "offline"):
        lines.append(_dim(tr("Transitous does not answer; try again later."), 13))
    elif t.reason is None:
        lines.append(_dim(tr("Transitous found no way."), 13))
    if on_get_there is not None:
        lines.append(
            ft.Row(
                [
                    ft.TextButton(
                        tr("Get There"),
                        icon=ft.Icons.DIRECTIONS_OUTLINED,
                        on_click=lambda _: on_get_there(t),
                        data={"get_there": kind},
                    )
                ]
            )
        )
    return ft.Container(
        ft.Column(lines, spacing=4, tight=True),
        bgcolor=ft.Colors.SURFACE_CONTAINER,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        border_radius=LIST_RADIUS,
        padding=ft.Padding.only(left=16, right=8, top=12, bottom=4),
        data={"transfer": kind},
    )


def _due(r: ExtractedReservation, part: str | None) -> tuple[datetime, datetime] | None:
    """When an element is something to do: a stay split in two is due at its check-in
    only, its check-out being an element of its own (S072)."""
    if r.type == LODGING and part is None and _when(r, "checkout") is not None:
        start = _when(r, None)
        return (start[0], start[0]) if start is not None else None
    return _when(r, part)


def next_segment(trip: Trip, now: datetime) -> ExtractedReservation | None:
    """The first reservation not finished yet; a cancelled one never is (S010c), nor a
    planned outing, which is not something to leave for (S033), nor a stay already
    checked in (S072)."""
    for r in trip.reservations:
        timing = _due(r, None)
        if timing is not None and timing[1] >= now and not cancelled(r) and not is_planned(r):
            return r
    return None


def _header(trip: Trip, trailing: ft.Control | None = None) -> ft.Control:
    names = same_people(n for r in trip.reservations for n in travellers(r))  # S073: case aside
    caption = [date_range(trip.start, trip.end)]
    if names:
        caption.append(ngettext("{n} traveller", "{n} travellers", len(names)).format(n=len(names)))
    under: ft.Control = _dim(" · ".join(caption), 13)
    if trip.kind == "outing":  # S032
        under = ft.Row([chip(tr("Outing"), "outing"), under], spacing=8, wrap=True, run_spacing=4)
    texts = ft.Column(
        [ft.Text(trip.name, size=26, weight=ft.FontWeight.W_700), under],
        spacing=2,
        expand=True,
    )
    avatars = ft.Row([_avatar(n, i) for i, n in enumerate(names[:4])], spacing=0)
    return ft.Row(
        [texts, avatars, *([trailing] if trailing else [])],
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )


def jump_entries(trip: Trip, on_jump: OnTicket) -> list[ft.Control]:
    """One entry per segment: time and title; a click jumps to its card (S011)."""
    entries: list[ft.Control] = []
    for r in firsts(bookings(trip.reservations)):  # S005a: one entry per batch
        start, _ = span(r) or (trip.start, trip.start)
        entries.append(
            ft.Container(
                ft.Row(
                    [
                        ft.Icon(
                            icon_of(r),
                            size=18,
                            color=ft.Colors.ON_SURFACE_VARIANT,
                        ),
                        ft.Column(
                            [
                                ft.Text(_title(r), size=14, weight=ft.FontWeight.W_600),
                                _dim(moment_text(r, start), 12),
                            ],
                            spacing=0,
                            tight=True,
                            expand=True,
                        ),
                    ],
                    spacing=10,
                ),
                padding=ft.Padding.symmetric(horizontal=12, vertical=8),
                border_radius=8,
                on_click=lambda _, r=r: on_jump(r),
                data={"jump": segment_ref(r)},
            )
        )
    return entries


def jump_panel(trip: Trip, on_jump: OnTicket) -> ft.Control:
    """The wide window's left index: it only jumps, it never changes the view (ADR-0007)."""
    return ft.Container(
        ft.Column(
            [_dim(tr("Jump to"), 12.5), *jump_entries(trip, on_jump)],
            spacing=2,
            scroll=ft.ScrollMode.AUTO,
        ),
        width=240,
        padding=ft.Padding.only(right=12, top=8),
        data={"jump_panel": True},
    )


def elements(trip: Trip) -> list[tuple[ExtractedReservation, str | None]]:
    """What the timeline shows, in time order: each booking, a rental car as its pick-up
    and its drop-off (S031b), and a stay as its card and its check-out (S072)."""
    found: list[tuple[ExtractedReservation, str | None]] = []
    for r in firsts(bookings(trip.reservations)):  # S074, S005a: one card per batch
        if r.type == RENTAL:
            parts = [p for p in ("pickup", "dropoff") if _when(r, p) is not None]
            found += [(r, p) for p in parts] if len(parts) == 2 else [(r, None)]
        elif r.type == LODGING and _when(r, "checkout") is not None and span(r) is not None:
            found += [(r, None), (r, "checkout")]  # S072
        else:
            found.append((r, None))
    return sorted(found, key=lambda e: (_when(*e) or (trip.start, trip.start))[0])


def trip_view(
    trip: Trip,
    now: datetime,
    on_ticket: OnTicket | None = None,
    on_open: OnTicket | None = None,
    highlight: str | None = None,
    trailing: ft.Control | None = None,
    on_link: OnLink | None = None,
    weather: Mapping[str, DayWeather] | None = None,
    live: Mapping[str, Live] | None = None,
    changed: Callable[[ExtractedReservation], PassChange | None] | None = None,
    on_connections: OnTicket | None = None,
    warning: Callable[[ExtractedReservation], str | None] | None = None,
    home: Country | None = None,
    transfers: Sequence[Transfer] = (),
    on_get_there: OnTransfer | None = None,
) -> ft.Column:
    """The timeline of ``trip``; ``weather``: the day's forecast by segment (S051);
    ``live``: Transitous's live data by segment (S040b); ``changed``: what a newer pass
    of a booking moved, not seen yet (S045b); ``on_connections``: look for another
    connection for a cancelled train or bus (S042a); ``transfers``: the ways from and to
    home (S043d), with ``on_get_there`` for each."""
    shown = elements(trip)
    upcoming = next(
        (
            (r, part)
            for r, part in shown
            if (t := _due(r, part)) is not None
            and t[1] >= now
            and not cancelled(r)
            and not is_planned(r)
        ),
        None,
    )
    blocks: list[ft.Control] = [_header(trip, trailing)]
    pending: list[ft.Control] = []
    # S043d: the way from home before the first train, the way home after the last
    blocks += [_transfer_card(t, on_get_there) for t in transfers if t.end.kind == "from_home"]

    def flush() -> None:
        if pending:
            blocks.append(_boxed(list(pending)))
            pending.clear()

    # between the cards: borders (S049a), then clock changes (S050), each at its time
    travelled = firsts([r for r in trip.reservations if not replaced(r)])  # S042b, S005a
    markers: list[tuple[datetime, int, ft.Control]] = [
        (c.at, 0, _border_card(c)) for c in border_crossings(travelled, home=home)
    ] + [(c.at, 1, _clock_row(c)) for c in clock_changes(travelled)]
    markers.sort(key=lambda m: (m[0], m[1]))
    previous: ExtractedReservation | None = None
    for r, part in shown:
        starts = _when(r, part)
        while markers and starts is not None and markers[0][0] <= starts[0]:
            flush()
            blocks.append(markers.pop(0)[2])
        between = [
            t
            for t in transfers
            if t.end.kind == "between" and t.end.reservation is r and t.end.part == part
        ]
        if between:  # S043e: the way here from the element before, after the border
            flush()
            blocks += [_transfer_card(t, on_get_there) for t in between]
        is_next = upcoming is not None and upcoming[0] is r and upcoming[1] == part
        link = connection(previous, r) if previous is not None and part is None else None
        card = segment_card(
            r,
            now,
            is_next,
            on_ticket,
            on_open,
            segment_ref(r) == highlight and part not in _LATER_PARTS,
            on_link,
            part,
            trip.kind == "outing",
            (weather or {}).get(segment_ref(r)) if part not in _LATER_PARTS else None,
            (live or {}).get(segment_ref(r)) if part is None else None,
            changed(r) if changed is not None and part is None else None,
            on_connections if part is None else None,
            warning(r) if warning is not None and part is None else None,
            len(batch_of(r, trip.reservations)) if part is None else 1,  # S005a
        )
        if is_next or density(r, now, part, (live or {}).get(segment_ref(r))) == "disruption":
            flush()
            if link:
                blocks.append(_connection_row(link))
            blocks.append(card)
        else:
            if link:
                flush()
                blocks.append(_connection_row(link))
            pending.append(card)
        previous = r
    flush()
    blocks += [marker for _, _, marker in markers]  # after the last card
    blocks += [_transfer_card(t, on_get_there) for t in transfers if t.end.kind == "home"]
    # A Column, not a ListView: scroll_to(scroll_key=...) only works when every item is built.
    return ft.Column(blocks, spacing=12, scroll=ft.ScrollMode.AUTO, expand=True)
