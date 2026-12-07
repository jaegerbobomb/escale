"""S079 — a newer file updates a booking Escale already has: its non-empty values win."""

from __future__ import annotations

import asyncio
from typing import Any

import pytest
from pytest_bdd import given, scenario, then, when

from escale_core.adapters.fake_extractor import FakeExtractor
from escale_core.extraction import Document, ExtractedReservation, ExtractionResult
from escale_core.importer import Imported, Importer, compare, refreshed
from escale_core.importer import reservation_from_jsonld as parsed
from escale_core.store import InMemoryReservationStore


def train(**ticket: Any) -> dict[str, Any]:
    raw: dict[str, Any] = {
        "@type": "TrainReservation",
        "reservationNumber": "ABC123",
        "underName": {"@type": "Person", "name": "Jane Doe"},
        "reservationFor": {
            "@type": "TrainTrip",
            "trainNumber": "TGV 9339",
            "departureStation": {"@type": "TrainStation", "name": "Paris Gare de Lyon"},
            "departureTime": "2027-07-08T08:04:00+02:00",
            "arrivalStation": {"@type": "TrainStation", "name": "Lyon Part-Dieu"},
            "arrivalTime": "2027-07-08T10:00:00+02:00",
        },
    }
    if ticket:
        raw["reservedTicket"] = {"@type": "Ticket", **ticket}
    return raw


def reservation(raw: dict[str, Any]) -> ExtractedReservation:
    r = parsed(raw, ())
    assert r is not None
    return r


def seat(n: str) -> dict[str, Any]:
    return {"@type": "Seat", "seatNumber": n}


class World:
    def __init__(self) -> None:
        self.store = InMemoryReservationStore()
        self.importer = Importer(FakeExtractor([]), self.store)
        self.imported: Imported | None = None

    def keep(self, raw: dict[str, Any]) -> None:
        asyncio.run(self.store.add(None, [reservation(raw)]))

    def confirm(self, raw: dict[str, Any]) -> Imported:
        result = ExtractionResult(
            Document("doc", "ticket.pdf", "application/pdf"), (reservation(raw),)
        )
        self.imported = asyncio.run(self.importer.confirm(result))
        return self.imported

    def stored(self) -> ExtractedReservation:
        [r] = asyncio.run(self.store.reservations())
        return r


@pytest.fixture
def world() -> World:
    return World()


@scenario("S079.feature", "An empty value keeps Escale's")
def test_an_empty_value_keeps_escale_s() -> None:
    pass


@given("a saved train reservation with seat 42")
def saved_with_seat(world: World) -> None:
    world.keep(train(ticketedSeat=seat("42")))


@when("a file with the same reservation and no seat is imported and confirmed")
def same_without_seat(world: World) -> None:
    world.confirm(train())


@then("the reservation keeps seat 42")
def keeps_seat(world: World) -> None:
    assert world.stored().raw["reservedTicket"]["ticketedSeat"]["seatNumber"] == "42"


# --- the rule ---


def test_a_newer_non_empty_value_wins() -> None:
    ours = train(ticketedSeat=seat("42"))
    theirs = train(ticketedSeat=seat("51"), ticketToken="qrCode:X")
    merged = refreshed(ours, theirs)
    assert merged["reservedTicket"]["ticketedSeat"]["seatNumber"] == "51"
    assert merged["reservedTicket"]["ticketToken"] == "qrCode:X"


def test_an_empty_string_or_list_keeps_ours() -> None:
    ours = {"a": "1", "b": [1], "c": {"d": "2"}}
    assert refreshed(ours, {"a": "", "b": [], "c": {"d": None}}) == ours


def test_what_only_escale_has_stays() -> None:
    assert refreshed({"a": "1", "mine": "x"}, {"a": "2"}) == {"a": "2", "mine": "x"}


# --- confirm says what it did ---


def test_a_ticket_from_a_newer_file_is_kept(world: World) -> None:
    world.keep(train())
    assert world.confirm(train(ticketToken="aztecCode:M1DOE/JANE")) == Imported(0, 1, 0)
    assert world.stored().raw["reservedTicket"]["ticketToken"] == "aztecCode:M1DOE/JANE"


def test_the_same_file_again_is_nothing_new(world: World) -> None:
    world.keep(train())
    assert world.confirm(train()) == Imported(0, 0, 1)


def test_a_new_booking_is_added(world: World) -> None:
    assert world.confirm(train()) == Imported(1, 0, 0)


def test_a_changed_booking_is_sent_again_to_the_calendar(world: World) -> None:
    world.keep(train())
    asyncio.run(world.store.sent([world.stored()], "uid", "href", "etag"))
    assert asyncio.run(world.store.unsent()) == ()
    world.confirm(train(ticketToken="qrCode:X"))
    assert len(asyncio.run(world.store.unsent())) == 1


# --- what the sheet says before anything is saved ---


def test_compare_says_new_ticket_updated_or_same() -> None:
    stored = [reservation(train()), reservation({**train(), "reservationNumber": "OTHER"})]
    incoming = [
        reservation(train(ticketToken="qrCode:X")),
        reservation({**train(), "reservationNumber": "OTHER"}),
        reservation({**train(), "reservationNumber": "NEW"}),
        reservation({**train(), "reservationNumber": "OTHER", "modifiedTime": "2027-01-01"}),
    ]
    assert compare(stored, incoming) == ["ticket", "same", "new", "updated"]
