"""S083 — the ticket's lasting notice: which bookings, from when, until when."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from escale_core.importer import reservation_from_jsonld
from escale_core.reminders import reminders
from escale_core.ticket_notices import TicketNotice, ticket_notices

NOW = datetime.fromisoformat("2026-12-10T08:00:00+01:00")


def booking(raw: dict[str, Any]) -> Any:
    r = reservation_from_jsonld(raw, ())
    assert r is not None
    return r


def train(**extra: Any) -> Any:
    return booking(
        {
            "@type": "TrainReservation",
            "reservationNumber": "T1",
            "reservedTicket": {
                "@type": "Ticket",
                "ticketToken": "qrCode:DEMO",
                "ticketedSeat": {"@type": "Seat", "seatSection": "12", "seatNumber": "41"},
            },
            **extra,
            "reservationFor": {
                "@type": "TrainTrip",
                "trainNumber": "TGV 6613",
                "departureStation": {"@type": "TrainStation", "name": "Paris Gare de Lyon"},
                "departureTime": "2026-12-10T10:12:00+01:00",
                "arrivalStation": {"@type": "TrainStation", "name": "Lyon Part-Dieu"},
                "arrivalTime": "2026-12-10T12:10:00+01:00",
            },
        }
    )


def visit(end: str | None = None) -> Any:
    event: dict[str, Any] = {
        "@type": "Event",
        "name": "Musée des Confluences",
        "startDate": "2026-12-10T15:00:00+01:00",
    }
    if end:
        event["endDate"] = end
    return booking(
        {"@type": "EventReservation", "reservationNumber": "E1", "reservationFor": event}
    )


def key(r: Any) -> str:
    return str(r.reference)


def every(r: Any) -> bool:
    return True


def test_a_train_from_30_minutes_before_until_it_arrives() -> None:
    [notice] = ticket_notices([train()], NOW, every, key)
    assert notice == TicketNotice(
        "T1",
        datetime.fromisoformat("2026-12-10T09:42:00+01:00"),
        datetime.fromisoformat("2026-12-10T12:10:00+01:00"),
        "TGV 6613",
        "Coach 12, seat 41",
    )


def test_a_visit_an_hour_before_until_three_hours_after_it_starts() -> None:
    [notice] = ticket_notices([visit()], NOW, every, key)
    assert notice.title == "Musée des Confluences"
    assert (notice.start.strftime("%H:%M"), notice.end.strftime("%H:%M")) == ("14:00", "18:00")
    [ends] = ticket_notices([visit("2026-12-10T16:30:00+01:00")], NOW, every, key)
    assert ends.end.strftime("%H:%M") == "16:30"


def test_already_needed_starts_now_and_over_is_gone() -> None:
    [now] = ticket_notices(
        [train()], datetime.fromisoformat("2026-12-10T11:00:00+01:00"), every, key
    )
    assert now.start.strftime("%H:%M") == "11:00"
    late = datetime.fromisoformat("2026-12-10T12:30:00+01:00")
    assert ticket_notices([train()], late, every, key) == []


def test_no_ticket_cancelled_or_far_away_has_none() -> None:
    assert ticket_notices([train()], NOW, lambda r: False, key) == []
    cancelled = train(reservationStatus="http://schema.org/ReservationCancelled")
    assert ticket_notices([cancelled], NOW, every, key) == []
    assert ticket_notices([train()], NOW - timedelta(days=10), every, key) == []


def test_a_delay_moves_it() -> None:
    late = datetime.fromisoformat("2026-12-10T10:42:00+01:00")
    [notice] = ticket_notices([train()], NOW, every, key, expected=lambda r: late)
    assert (notice.start.strftime("%H:%M"), notice.end.strftime("%H:%M")) == ("10:12", "12:40")


def test_a_reminder_opens_its_booking() -> None:
    [reminder] = reminders([train()], NOW, key=key)
    assert reminder.key == "T1"
