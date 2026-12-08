"""S079 — a newer file updates a booking Escale already has: its non-empty values win."""

from __future__ import annotations

import asyncio
from typing import Any

import pytest
from pytest_bdd import given, scenario, then, when

from escale_core.adapters.fake_extractor import FakeExtractor
from escale_core.extraction import Document, ExtractedReservation, ExtractionResult
from escale_core.importer import Change, Imported, Importer, compare, refreshed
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
        self.changes: list[Change] = []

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


# --- a booking known only by its day (KDE's scanned boarding pass) ---


def flight(day_only: bool = False, name: str = "Jane Doe", **ticket: Any) -> dict[str, Any]:
    """AF 719 as Escale keeps it, or, ``day_only``, as KDE Itinerary keeps a boarding
    pass it scanned on its own: the day, no time, the name in the barcode's capitals."""
    trip: dict[str, Any] = {
        "@type": "Flight",
        "airline": {"@type": "Airline", "iataCode": "AF"},
        "flightNumber": "719",
        "departureAirport": {"@type": "Airport", "iataCode": "DSS"},
        "arrivalAirport": {"@type": "Airport", "iataCode": "CDG"},
    }
    if day_only:
        trip["departureDay"] = "2026-12-07"
    else:
        trip["departureTime"] = "2026-12-07T23:55:00+00:00"
        trip["arrivalTime"] = "2026-12-08T07:30:00+01:00"
    raw: dict[str, Any] = {
        "@type": "FlightReservation",
        "reservationNumber": "Y5D95Y",
        "underName": {"@type": "Person", "name": name},
        "reservationFor": trip,
    }
    if ticket:
        raw["reservedTicket"] = {"@type": "Ticket", **ticket}
    return raw


PASS = "aztecCode:M1DOE/JANE"


def scanned() -> dict[str, Any]:
    return flight(day_only=True, name="JANE DOE", ticketToken=PASS)


@scenario("S079.feature", "A boarding pass known only by its day")
def test_a_boarding_pass_known_only_by_its_day() -> None:
    pass


@given("a saved flight with its departure time and no ticket")
def saved_flight(world: World) -> None:
    world.keep(flight())


@when(
    "a file holds the same flight known only by its day, with its boarding pass and the "
    "traveller's name in capitals"
)
def file_with_day_only(world: World) -> None:
    world.changes = compare(asyncio.run(world.store.reservations()), [reservation(scanned())])


@then("the confirmation says the flight gets its ticket")
def says_ticket(world: World) -> None:
    assert world.changes == ["ticket"]


@then("after confirming, the flight keeps its departure time and has the boarding pass barcode")
def keeps_time_and_gets_pass(world: World) -> None:
    world.confirm(scanned())
    [r] = asyncio.run(world.store.reservations())
    assert r.raw["reservedTicket"]["ticketToken"] == PASS
    assert r.departure is not None and r.departure.time is not None
    assert r.departure.time.isoformat() == "2026-12-07T23:55:00+00:00"


@scenario("S079.feature", "A copy known only by its day is removed")
def test_a_copy_known_only_by_its_day_is_removed() -> None:
    pass


@given("a saved flight with its departure time, and a copy of it known only by its day")
def saved_flight_and_copy(world: World) -> None:
    world.keep(flight())
    world.keep(scanned())


@when("a file with the flight's boarding pass, known only by its day, is imported and confirmed")
def confirm_day_only(world: World) -> None:
    world.confirm(scanned())


@then("the flight has the boarding pass barcode")
def flight_has_pass(world: World) -> None:
    [r] = [s for s in asyncio.run(world.store.reservations()) if s.departure and s.departure.time]
    assert r.raw["reservedTicket"]["ticketToken"] == PASS


@then("the copy is gone")
def copy_gone(world: World) -> None:
    assert len(asyncio.run(world.store.reservations())) == 1


@then("Escale says one booking was updated and one copy removed")
def says_updated_and_removed(world: World) -> None:
    assert world.imported == Imported(updated=1, removed=1)


def test_another_flight_number_is_another_booking(world: World) -> None:
    world.keep(flight())
    other = scanned()
    other["reservationFor"]["flightNumber"] = "718"
    assert world.confirm(other) == Imported(added=1)


def test_another_traveller_is_another_booking(world: World) -> None:
    world.keep(flight())
    assert world.confirm(flight(day_only=True, name="JOHN DOE", ticketToken=PASS)) == Imported(
        added=1
    )


def test_a_day_only_copy_alone_is_still_nothing_new(world: World) -> None:
    world.keep(scanned())
    assert world.confirm(scanned()) == Imported(same=1)


def test_a_time_saved_in_another_zone_still_matches_its_day(world: World) -> None:
    saved = flight()
    saved["reservationFor"]["departureTime"] = "2026-12-08T00:55:00+01:00"  # Paris
    world.keep(saved)
    assert world.confirm(scanned()) == Imported(updated=1)


def test_two_days_apart_is_another_booking(world: World) -> None:
    world.keep(flight())
    other = scanned()
    other["reservationFor"]["departureDay"] = "2026-12-09"
    assert world.confirm(other) == Imported(added=1)
