"""S050 — the timeline says when the clock changes: another time zone, or DST."""

from __future__ import annotations

from typing import Any

import pytest
from pytest_bdd import given, scenarios, then

from escale_core.clocks import clock_changes, zone_of_country
from escale_core.extraction import ExtractedReservation
from escale_core.importer import reservation_from_jsonld

scenarios("S050.feature")


def stay(ref: str, start: str, end: str, country: str | None = "FR") -> ExtractedReservation:
    address: dict[str, Any] = {"@type": "PostalAddress", "addressLocality": "Paris"}
    if country:
        address["addressCountry"] = country
    r = reservation_from_jsonld(
        {
            "@type": "LodgingReservation",
            "reservationNumber": ref,
            "reservationFor": {"@type": "LodgingBusiness", "name": "Hôtel", "address": address},
            "checkinTime": start,
            "checkoutTime": end,
        },
        (),
    )
    assert r is not None
    return r


def train(dep: Any, arr: Any, a: str = "Paris", b: str = "London") -> ExtractedReservation:
    def station(name: str) -> dict[str, Any]:
        return {
            "@type": "TrainStation",
            "name": f"{name} station",
            "address": {"@type": "PostalAddress", "addressLocality": name},
        }

    r = reservation_from_jsonld(
        {
            "@type": "TrainReservation",
            "reservationNumber": "T1",
            "reservationFor": {
                "@type": "TrainTrip",
                "departureStation": station(a),
                "arrivalStation": station(b),
                "departureTime": dep,
                "arrivalTime": arr,
            },
        },
        (),
    )
    assert r is not None
    return r


@pytest.fixture
def world() -> dict[str, Any]:
    return {}


@given("a trip from 24 to 27 October 2026 in Paris")
def paris_in_october(world: dict[str, Any]) -> None:
    world["trip"] = [stay("H1", "2026-10-24T15:00:00+02:00", "2026-10-27T11:00:00+01:00")]


@then('the timeline shows a "Clocks go back 1 h" marker on 25 October')
def dst_marker(world: dict[str, Any]) -> None:
    [change] = clock_changes(world["trip"])
    assert change.kind == "dst"
    assert change.text == "Clocks go back 1 h · Sun 25 Oct, 03:00"
    assert (change.at.year, change.at.month, change.at.day) == (2026, 10, 25)
    assert change.at.utcoffset() is not None


@given("a train from Paris to London")
def paris_london(world: dict[str, Any]) -> None:
    world["trip"] = [train("2026-07-08T08:01:00+02:00", "2026-07-08T09:30:00+01:00")]


@then('the timeline shows "London time: 1 h behind" after the train')
def zone_marker(world: dict[str, Any]) -> None:
    [change] = clock_changes(world["trip"])
    assert change.kind == "zone" and change.text == "London time: 1 h behind"
    assert change.at.isoformat() == "2026-07-08T09:30:00+01:00"  # when the train arrives


# --- details ---


def test_the_way_back_is_ahead() -> None:
    [change] = clock_changes(
        [train("2026-07-10T17:04:00+01:00", "2026-07-10T20:30:00+02:00", "London", "Paris")]
    )
    assert change.text == "Paris time: 1 h ahead"


def test_no_change_no_marker() -> None:
    assert (
        clock_changes([stay("H1", "2026-07-08T15:00:00+02:00", "2026-07-10T11:00:00+02:00")]) == []
    )


def test_without_a_known_zone_there_is_no_dst_marker() -> None:
    trip = [stay("H1", "2026-10-24T15:00:00+02:00", "2026-10-27T11:00:00+01:00", country=None)]
    assert clock_changes(trip) == []


def test_kitinerary_s_timezone_names_the_zone() -> None:
    def moment(value: str) -> dict[str, str]:
        return {"@type": "QDateTime", "@value": value, "timezone": "Europe/Paris"}

    trip = [stay("H1", "2026-03-27T15:00:00+01:00", "2026-03-30T11:00:00+02:00", country=None)]
    raw = dict(trip[0].raw)
    raw["checkinTime"] = moment("2026-03-27T15:00:00+01:00")
    raw["checkoutTime"] = moment("2026-03-30T11:00:00+02:00")
    with_zone = reservation_from_jsonld(raw, ())
    assert with_zone is not None
    [change] = clock_changes([with_zone])
    assert change.text == "Clocks go forward 1 h · Sun 29 Mar, 02:00" and change.at.day == 29


def test_countries_with_one_zone() -> None:
    assert zone_of_country("FR") == "Europe/Paris"
    assert zone_of_country("gb") == "Europe/London"
    assert zone_of_country("US") is None  # several zones: no guess
    assert zone_of_country("") is None


def test_a_night_train_within_one_zone_is_not_a_zone_change() -> None:
    night = train("2026-10-24T22:00:00+02:00", "2026-10-25T08:00:00+01:00", "Paris", "Nice")
    raw = dict(night.raw)
    trip = dict(raw["reservationFor"])
    for key in ("departureStation", "arrivalStation"):
        place = dict(trip[key])
        place["address"] = {**place["address"], "addressCountry": "FR"}
        trip[key] = place
    raw["reservationFor"] = trip
    fixed = reservation_from_jsonld(raw, ())
    assert fixed is not None
    assert [c.kind for c in clock_changes([fixed])] == ["dst"]
