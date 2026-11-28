"""S012 — editing a train: the fields of KDE Itinerary's ``TrainEditor``, their
validation, and how they are written back."""

from __future__ import annotations

import time
from collections.abc import Iterator
from dataclasses import fields, replace
from typing import Any

import pytest

from escale_core.importer import reservation_from_jsonld
from escale_core.transit_edit import edited, new_train, problems, train_fields


@pytest.fixture(autouse=True)
def paris(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("TZ", "Europe/Paris")
    time.tzset()
    yield
    monkeypatch.undo()
    time.tzset()


TRAIN: dict[str, Any] = {
    "@type": "TrainReservation",
    "reservationNumber": "ESC-T1",
    "reservedTicket": {
        "@type": "Ticket",
        "ticketToken": "qrCode:X",
        "ticketedSeat": {
            "@type": "Seat",
            "seatSection": "12",
            "seatNumber": "41",
            "seatingType": "2",
        },
    },
    "reservationFor": {
        "@type": "TrainTrip",
        "trainName": "Eurostar",
        "trainNumber": "9014",
        "departureStation": {"@type": "TrainStation", "name": "Paris Gare du Nord"},
        "departurePlatform": "4",
        "departureTime": {
            "@type": "QDateTime",
            "@value": "2026-07-08T08:01:00+02:00",
            "timezone": "Europe/Paris",
        },
        "arrivalStation": {"@type": "TrainStation", "name": "London St Pancras"},
        "arrivalTime": {
            "@type": "QDateTime",
            "@value": "2026-07-08T09:30:00+01:00",
            "timezone": "Europe/London",
        },
    },
}


def train() -> Any:
    r = reservation_from_jsonld(TRAIN, ("doc",))
    assert r is not None
    return r


def test_the_train_fields_are_read_from_the_booking() -> None:
    f = train_fields(train())
    assert f.number == "Eurostar 9014"
    assert (f.departure_name, f.departure_platform, f.departure_time) == (
        "Paris Gare du Nord",
        "4",
        "08:01",
    )
    assert (f.arrival_name, f.arrival_time) == ("London St Pancras", "09:30")  # London time
    assert (f.coach, f.seat, f.travel_class) == ("12", "41", "2")
    assert problems(f, train()) == []


def test_no_field_is_real_time_data() -> None:
    names = {f.name for f in fields(train_fields(train()))}
    assert not {n for n in names if "delay" in n or "expected" in n or "live" in n}


def test_a_new_train_needs_both_stations_and_a_departure() -> None:
    blank = new_train()
    assert blank.type == "TrainReservation" and blank.subject_of == ()
    assert problems(train_fields(blank), blank) == [
        "The departure station is required.",
        "The arrival station is required.",
        "The departure time is required.",
    ]


def test_correcting_the_seat_keeps_the_rest_of_the_ticket() -> None:
    new = edited(train(), replace(train_fields(train()), seat="48"))
    ticket = new.raw["reservedTicket"]
    assert ticket["ticketedSeat"] == {
        "@type": "Seat",
        "seatSection": "12",
        "seatNumber": "48",
        "seatingType": "2",
    }
    assert ticket["ticketToken"] == "qrCode:X"
    assert new.raw["reservationFor"] == TRAIN["reservationFor"]
    assert new.subject_of == ("doc",)


def test_editing_writes_kde_s_json_ld() -> None:
    f = replace(
        train_fields(train()),
        number="TGV 9015",
        coach="",
        travel_class="1",
        arrival_time="09:45",
        arrival_platform="5",
    )
    trip = edited(train(), f).raw["reservationFor"]
    assert "trainName" not in trip and trip["trainNumber"] == "TGV 9015"  # as KDE writes it
    assert trip["arrivalTime"]["@value"] == "2026-07-08T09:45:00+01:00"
    assert trip["arrivalTime"]["timezone"] == "Europe/London"
    assert trip["arrivalPlatform"] == "5"
    seat = edited(train(), f).raw["reservedTicket"]["ticketedSeat"]
    assert "seatSection" not in seat and seat["seatingType"] == "1"


def test_an_untouched_train_is_unchanged() -> None:
    assert edited(train(), train_fields(train())).raw == train().raw
