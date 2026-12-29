"""A segment's detail, in place of the timeline (S011, ADR-0007).

"‹ <trip>", in the header bar (ADR-0008), goes back to the timeline, scrolled to the
segment with its card highlighted.
A stay (``stay_view``, S017a) and a transport (``transport_view``, S062) have layouts
of their own. Editing comes with S012 (train)
and S017b (stay).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from typing import Any

import flet as ft

from escale_core.extraction import ExtractedReservation
from escale_core.i18n import tr
from escale_core.importer import parse_datetime
from escale_core.pass_changes import PassChange
from escale_core.stays import cancelled
from escale_core.transitous import Call
from escale_core.trips import span
from escale_flet.import_sheet import format_when, headline, travellers
from escale_flet.outing_view import VENUE_TYPES, venue_header
from escale_flet.stay_view import Opener, action_rows, opens, primary, stay_body
from escale_flet.transport_view import Warned, transport_body

Action = Callable[[Any], Any]
Row = tuple[str, str, str | None]
"""Label, value, and the link the row opens, if any."""


def _m(value: object) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _row(label: str, value: str, on_click: Action | None = None) -> ft.Control:
    text = ft.Column(
        [
            ft.Text(label, size=12.5, color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Text(value, size=15, color=ft.Colors.PRIMARY if on_click else None),
        ],
        spacing=2,
        tight=True,
        expand=True,
    )
    trailing = [ft.Icon(ft.Icons.OPEN_IN_NEW, size=16, color=ft.Colors.PRIMARY)] if on_click else []
    return ft.Container(
        ft.Row([text, *trailing], vertical_alignment=ft.CrossAxisAlignment.CENTER),
        padding=ft.Padding.symmetric(horizontal=16, vertical=10),
        on_click=on_click,
        data={"row": label},
    )


def _rows(r: ExtractedReservation) -> list[Row]:
    """Rows of a booking that is neither a transport (``transport_view``) nor a stay."""
    target = _m(r.raw.get("reservationFor"))
    rows: list[Row] = []
    if r.type == "RentalCarReservation":  # S031b, as KDE Itinerary's CarRentalPage
        return [*_rental(r, target), *_booking(r)]
    timing = span(r)
    if timing is not None:
        start, _ = timing
        rows.append((tr("When"), format_when(start), None))
    place = _m(target.get("location")) or target
    postal = _m(place.get("address"))
    where = [place.get("name"), postal.get("streetAddress"), postal.get("addressLocality")]
    text = ", ".join(str(w) for w in dict.fromkeys(where) if isinstance(w, str) and w)
    if text:
        rows.append((tr("Place"), text, None))
    return [*rows, *_booking(r)]


def _booking(r: ExtractedReservation) -> list[Row]:
    rows: list[Row] = []
    names = travellers(r)
    if names:
        rows.append((tr("Travellers"), ", ".join(names), None))
    if r.reference:
        rows.append((tr("Booking reference"), r.reference, None))
    if cancelled(r):
        rows.append((tr("Status"), tr("Cancelled"), None))
    return rows


def _rental(r: ExtractedReservation, car: Mapping[str, Any]) -> list[Row]:
    rows: list[Row] = []
    for label, time_key, place_key in (
        (tr("Pick-up"), "pickupTime", "pickupLocation"),
        (tr("Drop-off"), "dropoffTime", "dropoffLocation"),
    ):
        moment = parse_datetime(r.raw.get(time_key))
        place = _m(r.raw.get(place_key))
        town = _m(place.get("address")).get("addressLocality")
        where = [w for w in (place.get("name"), town) if isinstance(w, str) and w]
        parts = [format_when(moment) if moment else None, ", ".join(dict.fromkeys(where))]
        text = " · ".join(p for p in parts if p)
        if text:
            rows.append((label, text, None))
    model = [car.get(k) for k in ("name", "model")]
    vehicle = " ".join(dict.fromkeys(m for m in model if isinstance(m, str) and m))
    if vehicle:
        rows.append((tr("Vehicle"), vehicle, None))
    company = _m(car.get("rentalCompany")).get("name")
    if isinstance(company, str) and company:
        rows.append((tr("Company"), company, None))
    return rows


def detail_view(
    r: ExtractedReservation,
    on_ticket: Action | None,
    on_document: Action | None = None,
    on_share: Action | None = None,
    open_url: Opener | None = None,
    titled: bool = True,
    on_map: Action | None = None,
    on_complete: Action | None = None,
    tracking: str | None = None,
    on_find: Action | None = None,
    changed: PassChange | None = None,
    on_barcode: Action | None = None,
    on_scan: Action | None = None,
    on_get_there: Action | None = None,
    on_departures: Action | None = None,
    warnings: Sequence[Warned] = (),
    stops: Sequence[Call] | str | None = None,
    now: datetime | None = None,
    documents: Sequence[tuple[str, Action]] = (),
    narrow: bool = False,
) -> ft.Control:
    """The booking's detail; back and Edit are in the header bar (ADR-0008). Without
    ``titled`` (a narrow window, whose header bar shows the title) no title repeats it.
    ``tracking``: whether a transport is followed live, or why not (S038). ``on_find``
    looks an event's or a table's place up in OpenStreetMap, ``on_map`` opens it
    (S075a). ``on_barcode`` adds the ticket's code from a picture or a PDF (S026a),
    ``on_scan`` with the phone's camera (S026b). ``on_get_there`` hands a journey's
    departure place to the user's routing app (S043a). ``documents``: those the user
    added (S088), each a row by its name. An event's or a table's starts with S103's
    header, "Show Ticket" under it, the whole width when ``narrow``."""
    if r.type == "LodgingReservation":
        return ft.Column(
            stay_body(r, open_url, on_document, titled, on_map, on_complete, documents),
            spacing=14,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            data={"detail": r.reference},
        )
    secondary: list[tuple[ft.IconData, str, Action]] = []
    if on_scan is not None:  # S026b
        secondary.append((ft.Icons.QR_CODE_SCANNER, tr("Scan barcode"), on_scan))
    if on_barcode is not None:  # S026a
        secondary.append((ft.Icons.QR_CODE_2, tr("Add barcode…"), on_barcode))
    if on_ticket is None and on_document is not None:
        secondary.append((ft.Icons.DESCRIPTION_OUTLINED, tr("Booking document"), on_document))
    secondary += [(ft.Icons.ATTACH_FILE, name, opener) for name, opener in documents]  # S088
    if on_share is not None:
        secondary.append((ft.Icons.SHARE_OUTLINED, tr("Share flight"), on_share))
    if on_find is not None:  # S075a
        secondary.append((ft.Icons.TRAVEL_EXPLORE, tr("Find in OpenStreetMap…"), on_find))
    if on_get_there is not None:  # S043a
        secondary.append((ft.Icons.DIRECTIONS_OUTLINED, tr("Get There"), on_get_there))
    if on_departures is not None:  # S086
        secondary.append((ft.Icons.DEPARTURE_BOARD_OUTLINED, tr("Departures"), on_departures))
    if on_map is not None:
        secondary.append((ft.Icons.MAP_OUTLINED, tr("Open in a map app"), on_map))
    if r.departure is not None or r.arrival is not None:
        return ft.Column(
            transport_body(
                r, on_ticket, secondary, titled, tracking, changed, warnings, stops, now
            ),
            spacing=14,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            data={"detail": r.reference},
        )
    venue = r.type in VENUE_TYPES  # S103: its own header, its time in it
    rows = [
        _row(label, value, opens(open_url, link) if open_url and link else None)
        for label, value, link in _rows(r)
        if not (venue and label == tr("When"))
    ]
    listed: list[ft.Control] = []
    for i, row in enumerate(rows):
        if i:
            listed.append(ft.Divider(height=1, thickness=1, color=ft.Colors.OUTLINE_VARIANT))
        listed.append(row)
    return ft.Column(
        [
            *(venue_header(r, now or datetime.now(UTC), on_ticket, narrow) if venue else []),
            *(
                [ft.Text(headline(r), size=26, weight=ft.FontWeight.W_700)]
                if titled and not venue
                else []
            ),
            *([ft.Row([primary(tr("Show Ticket"), on_ticket)])] if on_ticket and not venue else []),
            ft.Container(
                ft.Column(listed, spacing=0, tight=True),
                bgcolor=ft.Colors.SURFACE_CONTAINER,
                border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
                border_radius=12,
            ),
            *([action_rows(secondary)] if secondary else []),
        ],
        spacing=12,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
        data={"detail": r.reference},
    )
