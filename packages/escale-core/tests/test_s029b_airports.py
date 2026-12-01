"""S029b — the airport table, and airports chosen by IATA code in the flight editor."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime

from escale_core.airports import airport
from escale_core.flight_edit import edited, fields_of, new_flight, problems
from escale_core.importer import parse_datetime


def test_an_airport_by_its_code() -> None:
    cdg = airport("cdg ")
    assert cdg is not None
    assert cdg.iata == "CDG" and cdg.country == "FR" and cdg.zone == "Europe/Paris"
    assert "Charles de Gaulle" in cdg.name
    assert airport("XQZ") is None and airport("") is None and airport("PARIS") is None


def filled(**changes: str) -> object:
    blank = new_flight()
    values = replace(
        fields_of(blank),
        flight_number="AF 1080",
        departure_airport="CDG",
        departure_date="2027-03-12",
        departure_time="07:15",
        arrival_airport="LHR",
        arrival_date="2027-03-12",
        arrival_time="07:40",
    )
    return replace(values, **changes)


def test_a_new_flight_takes_each_airport_s_time_zone() -> None:
    blank = new_flight()
    values = filled()
    assert problems(values, blank) == []  # type: ignore[arg-type]
    flight = edited(blank, values)  # type: ignore[arg-type]
    trip = flight.raw["reservationFor"]
    assert trip["departureAirport"]["iataCode"] == "CDG"
    assert trip["departureAirport"]["geo"]["latitude"] > 48
    assert trip["arrivalAirport"]["address"]["addressCountry"] == "GB"
    leave = parse_datetime(trip["departureTime"])
    reach = parse_datetime(trip["arrivalTime"])
    assert leave == datetime.fromisoformat("2027-03-12T07:15:00+01:00")
    assert reach == datetime.fromisoformat("2027-03-12T07:40:00+00:00")
    assert trip["departureTime"]["timezone"] == "Europe/Paris"
    assert trip["arrivalTime"]["timezone"] == "Europe/London"
    assert flight.departure is not None and flight.departure.code == "CDG"
    assert fields_of(flight).departure_airport == "CDG"


def test_an_unknown_code_cannot_be_saved() -> None:
    blank = new_flight()
    found = problems(filled(departure_airport="XQZ"), blank)  # type: ignore[arg-type]
    assert found == ["Unknown airport code: XQZ."]


def test_a_flight_from_a_ticket_keeps_an_airport_the_table_lacks() -> None:
    """An imported flight's airport stays as the ticket gave it, known or not."""
    from escale_core.importer import reservation_from_jsonld

    imported = reservation_from_jsonld(
        {
            "@type": "FlightReservation",
            "reservationFor": {
                "@type": "Flight",
                "departureAirport": {"@type": "Airport", "iataCode": "ZZZ", "name": "Somewhere"},
                "departureTime": "2027-03-12T07:15:00+01:00",
            },
        },
        (),
    )
    assert imported is not None
    values = replace(fields_of(imported), seat="12A")
    assert problems(values, imported) == []
    trip = edited(imported, values).raw["reservationFor"]
    assert trip["departureAirport"] == {"@type": "Airport", "iataCode": "ZZZ", "name": "Somewhere"}


def test_changing_the_airport_reads_the_time_in_its_zone() -> None:
    blank = new_flight()
    flight = edited(blank, filled())  # type: ignore[arg-type]
    moved = edited(flight, replace(fields_of(flight), departure_airport="JFK"))
    leave = parse_datetime(moved.raw["reservationFor"]["departureTime"])
    assert leave is not None and leave.utcoffset() is not None
    assert f"{leave:%H:%M}" == "07:15" and leave.utcoffset().total_seconds() == -5 * 3600  # type: ignore[union-attr]
