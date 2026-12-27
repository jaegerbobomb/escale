"""The flight editor (S029a): KDE Itinerary's ``FlightEditor`` fields, in an action
dialog. Each airport is chosen by its IATA code, its name shown under it (S029b)."""

from __future__ import annotations

from typing import Any

from escale_core.extraction import ExtractedReservation
from escale_core.flight_edit import FlightFields, fields_of, problems
from escale_core.i18n import tr
from escale_flet.editor import AIRPORT, DATE, TIME, EditorKind


def flight_kind(r: ExtractedReservation) -> EditorKind[FlightFields]:
    """The flight editor; the same for every flight (``r`` kept for the signature)."""
    groups: Any = (
        (tr("Flight"), (("flight_number", tr("Flight number"), "AF 718"),)),
        (
            tr("Departure"),
            (
                ("departure_airport", tr("Airport"), tr(AIRPORT)),
                ("departure_date", tr("Date"), tr(DATE)),
                ("departure_time", tr("Time"), tr(TIME)),
                ("boarding_time", tr("Boarding time"), tr(TIME)),
                ("departure_terminal", tr("Terminal"), ""),
                ("departure_gate", tr("Gate"), ""),
            ),
        ),
        (
            tr("Arrival"),
            (
                ("arrival_airport", tr("Airport"), tr(AIRPORT)),
                ("arrival_date", tr("Date"), tr(DATE)),
                ("arrival_time", tr("Time"), tr(TIME)),
                ("arrival_terminal", tr("Terminal"), ""),
            ),
        ),
        (tr("Booking"), (("seat", tr("Seat"), ""), ("reference", tr("Booking reference"), ""))),
    )
    return EditorKind(tr("Edit Flight"), groups, fields_of, problems)
