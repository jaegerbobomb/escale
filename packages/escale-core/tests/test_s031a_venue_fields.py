"""S031a — editing an event or a restaurant table: KDE Itinerary's fields, validation and
how they are written back."""

from __future__ import annotations

import time
from collections.abc import Iterator
from dataclasses import replace
from typing import Any

import pytest

from escale_core.importer import reservation_from_jsonld
from escale_core.venue_edit import (
    edited,
    event_fields,
    new_event,
    new_restaurant,
    problems,
    restaurant_fields,
)


@pytest.fixture(autouse=True)
def paris(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("TZ", "Europe/Paris")
    time.tzset()
    yield
    monkeypatch.undo()
    time.tzset()


EVENT: dict[str, Any] = {
    "@type": "EventReservation",
    "reservationNumber": "E1",
    "reservedTicket": {"@type": "Ticket", "ticketToken": "qrCode:X"},
    "reservationFor": {
        "@type": "Event",
        "name": "Tate Modern",
        "startDate": "2026-07-09T11:00:00+01:00",
        "url": "https://www.tate.org.uk",
        "location": {
            "@type": "Place",
            "name": "Tate Modern",
            "address": {
                "@type": "PostalAddress",
                "streetAddress": "Bankside",
                "addressLocality": "London",
            },
        },
    },
}


def event() -> Any:
    r = reservation_from_jsonld(EVENT, ("d",))
    assert r is not None
    return r


def test_the_event_fields_are_read() -> None:
    f = event_fields(event())
    assert (f.name, f.start_date, f.start_time, f.end_time) == (
        "Tate Modern",
        "2026-07-09",
        "11:00",
        "",
    )
    assert (f.venue_name, f.venue_street, f.venue_city) == ("Tate Modern", "Bankside", "London")
    assert (f.website, f.reference) == ("https://www.tate.org.uk", "E1")
    assert problems(f, event()) == []


def test_correcting_the_start_keeps_the_offset_and_the_rest() -> None:
    new = edited(
        event(),
        replace(
            event_fields(event()), start_time="14:00", door_time="13:30", door_date="2026-07-09"
        ),
    )
    target = new.raw["reservationFor"]
    assert target["startDate"] == "2026-07-09T14:00:00+01:00"
    assert target["doorTime"] == "2026-07-09T13:30:00+01:00"
    assert target["location"] == EVENT["reservationFor"]["location"]
    assert new.raw["reservedTicket"] == EVENT["reservedTicket"]
    assert new.subject_of == ("d",)


def test_an_untouched_event_is_unchanged() -> None:
    assert edited(event(), event_fields(event())).raw == event().raw


@pytest.mark.parametrize(
    ("change", "problem"),
    [
        ({"name": " "}, "The name is required."),
        ({"start_time": ""}, "The start is required."),
        ({"start_time": "25:00"}, "The start is not a valid date and time."),
        ({"end_date": "2026-07-09", "end_time": "10:00"}, "The end must be after the start."),
        ({"venue_latitude": "x"}, "The venue's coordinates are not valid."),
    ],
)
def test_what_cannot_be_saved(change: dict[str, str], problem: str) -> None:
    assert problems(replace(event_fields(event()), **change), event()) == [problem]


def test_a_new_restaurant_table() -> None:
    blank = new_restaurant()
    assert blank.type == "FoodEstablishmentReservation" and blank.subject_of == ()
    f = replace(
        restaurant_fields(blank),
        name="Chez Paul",
        street="8 rue de Charonne",
        city="Paris",
        start_date="2027-07-08",
        start_time="20:00",
        party_size="4",
        telephone="+33 1 47 00 34 57",
    )
    assert problems(f, blank) == []
    new = edited(blank, f)
    place = new.raw["reservationFor"]
    assert place["@type"] == "FoodEstablishment" and place["name"] == "Chez Paul"
    assert place["address"]["streetAddress"] == "8 rue de Charonne"
    assert place["telephone"] == "+33 1 47 00 34 57"
    assert new.raw["startTime"] == "2027-07-08T20:00:00+02:00"
    assert new.raw["partySize"] == 4
    assert restaurant_fields(new).party_size == "4"


def test_a_party_size_is_a_number() -> None:
    blank = new_restaurant()
    f = replace(
        restaurant_fields(blank),
        name="X",
        start_date="2027-07-08",
        start_time="20:00",
        party_size="four",
    )
    assert problems(f, blank) == ["The party size is not a number."]


def test_a_new_event_needs_a_name_and_a_start() -> None:
    blank = new_event()
    assert blank.type == "EventReservation"
    assert problems(event_fields(blank), blank) == [
        "The name is required.",
        "The start is required.",
    ]
