"""S068 — days without bookings stay in the trip (KDE Itinerary follows the places, not
the time gaps)."""

from __future__ import annotations

from typing import Any

import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core.extraction import ExtractedReservation
from escale_core.importer import reservation_from_jsonld
from escale_core.trips import Trip, group

scenarios("S068.feature")


def stay(town: str, checkin: str, checkout: str) -> ExtractedReservation:
    r = reservation_from_jsonld(
        {
            "@type": "LodgingReservation",
            "reservationNumber": f"H-{town}-{checkin}",
            "reservationFor": {
                "@type": "LodgingBusiness",
                "name": f"Hotel {town}",
                "address": {"@type": "PostalAddress", "addressLocality": town},
            },
            "checkinTime": f"2027-{checkin}T15:00:00+02:00",
            "checkoutTime": f"2027-{checkout}T11:00:00+02:00",
        },
        (),
    )
    assert r is not None
    return r


def concert(town: str, day: str) -> ExtractedReservation:
    r = reservation_from_jsonld(
        {
            "@type": "EventReservation",
            "reservationFor": {
                "@type": "Event",
                "name": "Concert",
                "startDate": f"2027-{day}T20:00:00+02:00",
                "location": {
                    "@type": "Place",
                    "name": "Salle",
                    "address": {"@type": "PostalAddress", "addressLocality": town},
                },
            },
        },
        (),
    )
    assert r is not None
    return r


def train(origin: str, destination: str, day: str) -> ExtractedReservation:
    r = reservation_from_jsonld(
        {
            "@type": "TrainReservation",
            "reservationNumber": f"T-{origin}-{day}",
            "reservationFor": {
                "@type": "TrainTrip",
                "departureStation": {"@type": "TrainStation", "name": origin},
                "departureTime": f"2027-{day}T08:00:00+02:00",
                "arrivalStation": {"@type": "TrainStation", "name": destination},
                "arrivalTime": f"2027-{day}T11:00:00+02:00",
            },
        },
        (),
    )
    assert r is not None
    return r


@pytest.fixture
def world() -> dict[str, Any]:
    return {}


@given("a hotel in Lyon from 3 to 5 July and a concert in Lyon on 8 July")
def lyon_and_concert(world: dict[str, Any]) -> None:
    world["bookings"] = [stay("Lyon", "07-03", "07-05"), concert("Lyon", "07-08")]


@given("a hotel in Lyon from 3 to 5 July and a hotel in Annecy from 7 to 9 July")
def lyon_and_annecy(world: dict[str, Any]) -> None:
    world["bookings"] = [stay("Lyon", "07-03", "07-05"), stay("Annecy", "07-07", "07-09")]


@given("a hotel in Lyon from 3 to 5 July and a hotel in Lille from 12 to 14 July")
def lyon_and_lille(world: dict[str, Any]) -> None:
    world["bookings"] = [stay("Lyon", "07-03", "07-05"), stay("Lille", "07-12", "07-14")]


@when("the reservations are grouped")
def grouped(world: dict[str, Any]) -> None:
    world["trips"] = group(world["bookings"])


@then('they form one trip "Lyon"')
def one_lyon(world: dict[str, Any]) -> None:
    trips: list[Trip] = world["trips"]
    assert [t.name for t in trips] == ["Lyon"]


@then("they form one trip")
def one_trip(world: dict[str, Any]) -> None:
    assert len(world["trips"]) == 1


@then("they form two trips")
def two_trips(world: dict[str, Any]) -> None:
    assert len(world["trips"]) == 2


# --- details ---


def test_back_home_a_trip_two_days_later_is_another_one() -> None:
    bookings = [
        train("Paris", "Lyon", "07-03"),
        train("Lyon", "Paris", "07-04"),
        train("Paris", "Lille", "07-06"),
    ]
    assert len(group(bookings)) == 2


def test_the_same_town_does_not_join_past_twenty_days() -> None:
    bookings = [stay("Lyon", "07-01", "07-03"), concert("Lyon", "07-25")]
    assert len(group(bookings)) == 2


def test_after_a_train_the_town_is_where_it_arrives() -> None:
    # Paris → Lyon, then (no return booked yet) a concert in Lyon five days later
    bookings = [train("Paris", "Lyon", "07-03"), concert("Lyon", "07-08")]
    assert len(group(bookings)) == 1
