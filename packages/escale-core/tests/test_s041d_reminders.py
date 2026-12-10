"""S041d — which reminders a phone plans before each departure, and when."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from escale_core.importer import reservation_from_jsonld
from escale_core.reminders import Reminder, name, reminders

NOW = datetime.fromisoformat("2026-12-10T08:00:00+01:00")
CANCELLED = "http://schema.org/ReservationCancelled"


def booking(raw: dict[str, Any]) -> Any:
    r = reservation_from_jsonld(raw, ())
    assert r is not None
    return r


def train(leaves: str = "2026-12-10T10:12:00+01:00", **extra: Any) -> Any:
    return booking(
        {
            "@type": "TrainReservation",
            "reservationNumber": "T1",
            **extra,
            "reservationFor": {
                "@type": "TrainTrip",
                "trainNumber": "TGV 6613",
                "departureStation": {"@type": "TrainStation", "name": "Paris Gare de Lyon"},
                "departurePlatform": "7",
                "departureTime": leaves,
                "arrivalStation": {"@type": "TrainStation", "name": "Lyon Part-Dieu"},
            },
        }
    )


def flight(**trip: Any) -> Any:
    return booking(
        {
            "@type": "FlightReservation",
            "reservationNumber": "F1",
            "reservationFor": {
                "@type": "Flight",
                "flightNumber": "1080",
                "airline": {"@type": "Airline", "iataCode": "AF"},
                "departureAirport": {"@type": "Airport", "iataCode": "CDG"},
                "departureTime": "2026-12-10T13:15:00+01:00",
                **trip,
            },
        }
    )


def test_a_train_30_minutes_before() -> None:
    [reminder] = reminders([train()], NOW)
    assert reminder == Reminder(
        datetime.fromisoformat("2026-12-10T09:42:00+01:00"),
        "TGV 6613 leaves at 10:12",
        "From Paris Gare de Lyon, platform 7",
    )


def test_a_flight_3_hours_before_and_at_boarding() -> None:
    found = reminders(
        [
            flight(
                departureTerminal="2E",
                boardingTime="2026-12-10T12:35:00+01:00",
                departureGate="K40",
            )
        ],
        NOW,
    )
    assert [(m.at.strftime("%H:%M"), m.title, m.body) for m in found] == [
        ("10:15", "AF 1080 leaves at 13:15", "From CDG terminal 2E"),
        ("12:35", "AF 1080: boarding at 12:35", "Gate K40"),
    ]


def test_nothing_for_what_is_past_cancelled_or_too_far() -> None:
    assert reminders([train("2026-12-10T07:00:00+01:00")], NOW) == []  # gone
    assert reminders([train(reservationStatus=CANCELLED)], NOW) == []  # replaced too
    assert reminders([train("2026-12-20T10:12:00+01:00")], NOW) == []  # in 10 days
    soon = reminders([train("2026-12-10T08:20:00+01:00")], NOW)
    assert soon == []  # leaves in 20 minutes: its reminder time is past


def test_a_known_delay_moves_the_reminder() -> None:
    late = datetime.fromisoformat("2026-12-10T10:27:00+01:00")
    [reminder] = reminders([train()], NOW, expected=lambda r: late)
    assert reminder.at.strftime("%H:%M") == "09:57"
    assert reminder.title == "TGV 6613 leaves at 10:27"


def test_stays_and_events_have_none() -> None:
    stay = booking(
        {
            "@type": "LodgingReservation",
            "reservationFor": {"@type": "LodgingBusiness", "name": "Hôtel"},
            "checkinTime": "2026-12-10T15:00:00+01:00",
        }
    )
    assert reminders([stay], NOW) == []


def test_names_without_a_number() -> None:
    bus = booking({"@type": "BusReservation", "reservationFor": {"@type": "BusTrip"}})
    assert name(bus) == "Your bus"
    assert name(flight()) == "AF 1080"


def test_reminders_come_in_time_order() -> None:
    found = reminders([flight(), train()], NOW)
    assert [m.at for m in found] == sorted(m.at for m in found)
