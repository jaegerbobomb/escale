"""S080 — no booking is hidden: a day without a time counts, and a booking with no date
at all is listed apart."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from escale_core.extraction import ExtractedReservation
from escale_core.ical_mapping import CalendarEntry, to_event
from escale_core.importer import reservation_from_jsonld
from escale_core.trips import group, span, undated


def flight(**trip: Any) -> ExtractedReservation:
    raw: dict[str, Any] = {
        "@type": "FlightReservation",
        "reservationNumber": "Y5D95Y",
        "underName": {"@type": "Person", "name": "JANE DOE"},
        "reservationFor": {
            "@type": "Flight",
            "airline": {"@type": "Airline", "iataCode": "AF"},
            "flightNumber": "719",
            "departureAirport": {"@type": "Airport", "iataCode": "DSS", "name": "Dakar"},
            "arrivalAirport": {"@type": "Airport", "iataCode": "CDG"},
            **trip,
        },
    }
    r = reservation_from_jsonld(raw, ())
    assert r is not None
    return r


def train_on(day: str) -> ExtractedReservation:
    r = reservation_from_jsonld(
        {
            "@type": "TrainReservation",
            "reservationNumber": "ABC",
            "reservationFor": {
                "@type": "TrainTrip",
                "trainNumber": "TGV 6201",
                "departureStation": {"@type": "TrainStation", "name": "Paris"},
                "arrivalStation": {"@type": "TrainStation", "name": "Lyon"},
                "departureDay": day,
            },
        },
        (),
    )
    assert r is not None
    return r


def restaurant_without_date() -> ExtractedReservation:
    r = reservation_from_jsonld(
        {
            "@type": "FoodEstablishmentReservation",
            "reservationNumber": "T1",
            "reservationFor": {"@type": "FoodEstablishment", "name": "Chez Lulu"},
        },
        (),
    )
    assert r is not None
    return r


def test_a_flight_known_only_by_its_day_takes_the_end_of_that_day() -> None:
    timing = span(flight(departureDay="2026-12-07"))
    assert timing is not None
    start, end = timing
    assert (start.date(), start.hour, start.minute) == (date(2026, 12, 7), 23, 59)
    assert end == start


def test_a_train_known_only_by_its_day_too() -> None:
    timing = span(train_on("2026-12-07"))
    assert timing is not None and timing[0].date() == date(2026, 12, 7)


def test_a_time_wins_over_the_day() -> None:
    timing = span(flight(departureDay="2026-12-07", departureTime="2026-12-07T23:55:00+00:00"))
    assert timing is not None and timing[0].hour == 23 and timing[0].minute == 55


def test_a_booking_known_only_by_its_day_joins_a_trip() -> None:
    r = flight(departureDay="2026-12-07")
    [trip] = group([r])
    assert trip.reservations == (r,)
    assert undated([r]) == ()


def test_a_booking_with_no_date_at_all_is_listed_apart() -> None:
    lost = restaurant_without_date()
    dated = flight(departureDay="2026-12-07")
    assert undated([dated, lost]) == (lost,)


def test_every_booking_is_in_a_trip_or_without_a_date() -> None:
    kept = [
        flight(departureDay="2026-12-07"),
        flight(departureTime="2026-11-24T16:30:00+01:00"),
        train_on("2027-01-03"),
        restaurant_without_date(),
        flight(),  # neither a time nor a day
    ]
    shown = [r for t in group(kept) for r in t.reservations] + list(undated(kept))
    assert sorted(map(id, shown)) == sorted(map(id, kept))


def test_its_calendar_event_is_all_day() -> None:
    event = to_event(CalendarEntry("uid", (flight(departureDay="2026-12-07"),)))
    assert event.decoded("DTSTART") == date(2026, 12, 7)
    assert event.decoded("DTEND") == date(2026, 12, 7) + timedelta(days=1)
