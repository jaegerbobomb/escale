"""S032 — bookings close in time and place, with no stay and no journey, form outings."""

from __future__ import annotations

from typing import Any

import pytest
from pytest_bdd import given, scenario, then

from escale_core.extraction import ExtractedReservation
from escale_core.importer import reservation_from_jsonld
from escale_core.trips import Destination, Trip, destinations, group

# the import sheet's scenario is bound in escale-flet (test_s032_import_sheet.py)


@scenario("S032.feature", "Concert and dinner")
def test_concert_and_dinner() -> None:
    pass


@scenario("S032.feature", "A hotel makes it a trip")
def test_a_hotel_makes_it_a_trip() -> None:
    pass


@scenario("S032.feature", "A morning and an evening")
def test_a_morning_and_an_evening() -> None:
    pass


@scenario("S032.feature", "Two days without a stay")
def test_two_days_without_a_stay() -> None:
    pass


def _venue(name: str, town: str) -> dict[str, Any]:
    return {
        "@type": "Place",
        "name": name,
        "address": {"@type": "PostalAddress", "addressLocality": town},
    }


def event(name: str, start: str, town: str = "Paris") -> ExtractedReservation:
    r = reservation_from_jsonld(
        {
            "@type": "EventReservation",
            "reservationFor": {
                "@type": "Event",
                "name": name,
                "startDate": f"{start}+01:00",
                "location": _venue(name, town),
            },
        },
        (),
    )
    assert r is not None
    return r


def table(name: str, start: str, town: str = "Paris") -> ExtractedReservation:
    r = reservation_from_jsonld(
        {
            "@type": "FoodEstablishmentReservation",
            "startTime": f"{start}+01:00",
            "reservationFor": {
                "@type": "FoodEstablishment",
                "name": name,
                "address": {"@type": "PostalAddress", "addressLocality": town},
            },
        },
        (),
    )
    assert r is not None
    return r


def hotel(start: str, end: str) -> ExtractedReservation:
    r = reservation_from_jsonld(
        {
            "@type": "LodgingReservation",
            "reservationFor": {
                "@type": "LodgingBusiness",
                "name": "Hôtel du Nord",
                "address": {"@type": "PostalAddress", "addressLocality": "Paris"},
            },
            "checkinTime": f"{start}+01:00",
            "checkoutTime": f"{end}+01:00",
        },
        (),
    )
    assert r is not None
    return r


DINNER = table("Le Grand Café", "2027-03-13T19:00:00")
CONCERT = event("Concert at the Philharmonie", "2027-03-13T21:00:00")


@pytest.fixture
def world() -> dict[str, Any]:
    return {"bookings": []}


def kinds(trips: list[Trip]) -> list[tuple[str, str]]:
    return [(t.kind, t.name) for t in trips]


@given("a restaurant at 19:00 and a concert at 21:00 the same day in Paris")
def dinner_and_concert(world: dict[str, Any]) -> None:
    world["bookings"] += [DINNER, CONCERT]


@then("they form one outing named after both")
def one_outing(world: dict[str, Any]) -> None:
    assert kinds(group(world["bookings"])) == [
        ("outing", "Le Grand Café + Concert at the Philharmonie")
    ]


@given("the same bookings and a stay that night")
def with_a_stay(world: dict[str, Any]) -> None:
    world["bookings"] += [DINNER, CONCERT, hotel("2027-03-13T15:00:00", "2027-03-14T11:00:00")]


@then("they form a trip, not an outing")
def a_trip(world: dict[str, Any]) -> None:
    [trip] = group(world["bookings"])
    assert trip.kind == "trip"


@given("a museum at 10:00 and a dinner at 20:00 the same day in Paris")
def morning_and_evening(world: dict[str, Any]) -> None:
    world["bookings"] += [
        event("Musée d'Orsay", "2027-03-13T10:00:00"),
        table("Le Grand Café", "2027-03-13T20:00:00"),
    ]


@then("they form two outings")
def two_outings(world: dict[str, Any]) -> None:
    assert [k for k, _ in kinds(group(world["bookings"]))] == ["outing", "outing"]


@given("a concert on Saturday at 21:00 and a museum on Sunday at 11:00 in Paris")
def two_days(world: dict[str, Any]) -> None:
    world["bookings"] += [
        event("Concert at the Philharmonie", "2027-03-13T21:00:00"),
        event("Musée d'Orsay", "2027-03-14T11:00:00"),
    ]


@then("they form two outings, not a trip")
def two_outings_no_trip(world: dict[str, Any]) -> None:
    assert [k for k, _ in kinds(group(world["bookings"]))] == ["outing", "outing"]


# --- details ---


def test_two_towns_the_same_evening_are_two_outings() -> None:
    trips = group([table("Bouchon", "2027-03-13T19:00:00", "Lyon"), CONCERT])
    assert [t.kind for t in trips] == ["outing", "outing"]


def test_four_hours_apart_is_still_one_outing() -> None:
    trips = group([event("Matinée", "2027-03-13T14:00:00"), DINNER])  # 14:00 → 19:00 is 5 h
    assert len(trips) == 2
    trips = group([event("Matinée", "2027-03-13T15:00:00"), DINNER])  # 4 h
    assert len(trips) == 1


def test_a_trip_with_a_journey_keeps_its_evenings() -> None:
    train = reservation_from_jsonld(
        {
            "@type": "TrainReservation",
            "reservationFor": {
                "@type": "TrainTrip",
                "departureStation": {"@type": "TrainStation", "name": "Lyon"},
                "arrivalStation": {"@type": "TrainStation", "name": "Paris"},
                "departureTime": "2027-03-13T08:00:00+01:00",
                "arrivalTime": "2027-03-13T10:00:00+01:00",
            },
        },
        (),
    )
    assert train is not None
    trips = group([train, event("Musée d'Orsay", "2027-03-13T11:00:00"), DINNER])
    assert [t.kind for t in trips] == ["trip"]


def test_outings_merged_by_hand_stay_together() -> None:
    from escale_core.store import identity

    museum = event("Musée d'Orsay", "2027-03-13T10:00:00")
    ids = {identity(museum): "day", identity(DINNER): "day"}
    assert len(group([museum, DINNER], ids=ids)) == 1


# --- #136: the kind of group a new booking starts, for the import sheet ---


def test_a_concert_on_its_own_starts_an_outing() -> None:
    assert destinations([], [CONCERT]) == [Destination(None, "outing")]


def test_a_stay_starts_a_trip() -> None:
    assert destinations([], [hotel("2027-03-13T15:00:00", "2027-03-14T11:00:00")]) == [
        Destination(None, "trip")
    ]


def test_a_concert_joins_the_dinner_s_outing() -> None:
    [joined] = destinations([DINNER], [CONCERT])
    assert joined.kind == "outing" and joined.name is not None
    assert "Le Grand Café" in joined.name
