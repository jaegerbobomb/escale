"""The flight editor (S029a): KDE Itinerary's ``FlightEditor`` fields, in an action
dialog. Each airport is chosen by its IATA code, its name shown under it (S029b)."""

from __future__ import annotations

from typing import Any

from escale_core.extraction import ExtractedReservation
from escale_core.flight_edit import FlightFields, fields_of, problems
from escale_flet.editor import AIRPORT, DATE, TIME, EditorKind


def flight_kind(r: ExtractedReservation) -> EditorKind[FlightFields]:
    """The flight editor; the same for every flight (``r`` kept for the signature)."""
    groups: Any = (
        ("Flight", (("flight_number", "Flight number", "AF 718"),)),
        (
            "Departure",
            (
                ("departure_airport", "Airport", AIRPORT),
                ("departure_date", "Date", DATE),
                ("departure_time", "Time", TIME),
                ("boarding_time", "Boarding time", TIME),
                ("departure_terminal", "Terminal", ""),
                ("departure_gate", "Gate", ""),
            ),
        ),
        (
            "Arrival",
            (
                ("arrival_airport", "Airport", AIRPORT),
                ("arrival_date", "Date", DATE),
                ("arrival_time", "Time", TIME),
                ("arrival_terminal", "Terminal", ""),
            ),
        ),
        ("Booking", (("seat", "Seat", ""), ("reference", "Booking reference", ""))),
    )
    return EditorKind("Edit Flight", groups, fields_of, problems)
