"""S049a — a card where the trip enters another country: currency, plugs, driving side."""

from __future__ import annotations

from typing import Any

import pytest
from pytest_bdd import given, parsers, scenarios, then

from escale_core.countries import border_crossings as _crossings
from escale_core.countries import country
from escale_core.extraction import ExtractedReservation
from escale_core.importer import reservation_from_jsonld
from escale_core.rates import Rates

scenarios("S049a.feature")


def border_crossings(reservations: Any) -> Any:
    """Without exchange rates (S049b), so that the shipped table does not matter here."""
    return _crossings(reservations, Rates({}))


def place(kind: str, town: str, country: str | None) -> dict[str, Any]:
    address: dict[str, Any] = {"@type": "PostalAddress", "addressLocality": town}
    if country is not None:
        address["addressCountry"] = country
    return {"@type": kind, "name": f"{town} station", "address": address}


def train(a: str, ca: str | None, b: str, cb: str | None, ref: str = "T1") -> ExtractedReservation:
    r = reservation_from_jsonld(
        {
            "@type": "TrainReservation",
            "reservationNumber": ref,
            "reservationFor": {
                "@type": "TrainTrip",
                "departureStation": place("TrainStation", a, ca),
                "arrivalStation": place("TrainStation", b, cb),
                "departureTime": "2026-07-08T08:01:00+02:00",
                "arrivalTime": "2026-07-08T09:30:00+01:00",
            },
        },
        (),
    )
    assert r is not None
    return r


def stay(town: str, country: Any, ref: str = "H1") -> ExtractedReservation:
    r = reservation_from_jsonld(
        {
            "@type": "LodgingReservation",
            "reservationNumber": ref,
            "reservationFor": {
                **place("LodgingBusiness", town, None),
                "address": {
                    "@type": "PostalAddress",
                    "addressLocality": town,
                    "addressCountry": country,
                },
            },
            "checkinTime": "2026-07-08T15:00:00+01:00",
            "checkoutTime": "2026-07-10T11:00:00+01:00",
        },
        (),
    )
    assert r is not None
    return r


@pytest.fixture
def world() -> dict[str, Any]:
    return {}


@given("a train from Paris to London")
def paris_london(world: dict[str, Any]) -> None:
    world["trip"] = [train("Paris", "FR", "London", "GB")]


@given("a train from Paris to Geneva")
def paris_geneva(world: dict[str, Any]) -> None:
    world["trip"] = [train("Paris", "FR", "Geneva", "CH")]


@given("a train from Paris to Brussels")
def paris_brussels(world: dict[str, Any]) -> None:
    world["trip"] = [train("Paris", "FR", "Brussels", "BE")]


@then(parsers.parse('a card at the arrival says "{title}"'))
def card_title(world: dict[str, Any], title: str) -> None:
    [crossing] = border_crossings(world["trip"])
    assert crossing.title == title
    assert crossing.at.isoformat() == "2026-07-08T09:30:00+01:00"


@then("it says the currency is GBP, plugs are type G and traffic drives on the left")
def london_facts(world: dict[str, Any]) -> None:
    [crossing] = border_crossings(world["trip"])
    assert crossing.facts == (
        "Currency: GBP",
        "Plugs: type G; C and E need an adapter",
        "Traffic drives on the left",
    )


@then(
    "the card says the currency is CHF and type E plugs need an adapter, without the driving side"
)
def geneva_facts(world: dict[str, Any]) -> None:
    [crossing] = border_crossings(world["trip"])
    assert crossing.title == "Entering Switzerland"
    assert crossing.facts == ("Currency: CHF", "Plugs: types C and J; E needs an adapter")


@then("no card is shown")
def no_card(world: dict[str, Any]) -> None:
    assert border_crossings(world["trip"]) == []


# --- details ---


def test_the_table_knows_common_countries() -> None:
    gb, ch, us = country("GB"), country("ch"), country("US")
    assert gb is not None and (gb.name, gb.currency, gb.drives_on, gb.plugs) == (
        "United Kingdom",
        "GBP",
        "left",
        "G",
    )
    assert ch is not None and (ch.currency, ch.plugs) == ("CHF", "CJ")
    assert us is not None and us.plugs == "AB"
    assert country("ZZ") is None


def test_a_country_by_name_or_as_an_object() -> None:
    trip = [
        train("Paris", "FR", "London", "GB"),
        stay("London", {"@type": "Country", "name": "GB"}),
    ]
    assert len(border_crossings(trip)) == 1
    named = [train("Paris", "France", "Geneva", "Switzerland")]
    [crossing] = border_crossings(named)
    assert crossing.title == "Entering Switzerland"


def test_the_way_back_is_a_crossing_too() -> None:
    there = train("Paris", "FR", "London", "GB")
    back = reservation_from_jsonld(
        {
            "@type": "TrainReservation",
            "reservationNumber": "T2",
            "reservationFor": {
                "@type": "TrainTrip",
                "departureStation": place("TrainStation", "London", "GB"),
                "arrivalStation": place("TrainStation", "Paris", "FR"),
                "departureTime": "2026-07-10T17:04:00+01:00",
                "arrivalTime": "2026-07-10T20:30:00+02:00",
            },
        },
        (),
    )
    assert back is not None
    titles = [c.title for c in border_crossings([there, back])]
    assert titles == ["Entering United Kingdom", "Entering France"]


def test_places_without_a_country_are_skipped() -> None:
    assert border_crossings([train("Paris", None, "London", None)]) == []
    assert len(border_crossings([train("Paris", "FR", "Ashford", None), stay("London", "GB")])) == 1


def test_an_unknown_country_gives_no_card() -> None:
    assert border_crossings([train("Paris", "FR", "Atlantis", "ZZ")]) == []


def test_french_plugs_fit_german_sockets() -> None:
    assert border_crossings([train("Paris", "FR", "Cologne", "DE")]) == []


def test_french_plugs_fit_italian_sockets() -> None:
    assert border_crossings([train("Paris", "FR", "Turin", "IT")]) == []
