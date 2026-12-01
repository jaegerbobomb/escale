"""S049b — an approximate exchange rate on the border card, from a table shipped with
Escale: the euro's fixed parities, and the ECB's reference rates refreshed at build."""

from __future__ import annotations

from typing import Any

import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core.countries import border_crossings
from escale_core.importer import reservation_from_jsonld
from escale_core.rates import Rates, rate_line, read_rates

scenarios("S049b.feature")

TABLE = """# test table
currency,per_euro,date,source
XOF,655.957,,fixed
GBP,0.85,2026-11-27,ECB
USD,1.05,2026-11-27,ECB
"""


def flight(a: str, ca: str, b: str, cb: str) -> Any:
    r = reservation_from_jsonld(
        {
            "@type": "FlightReservation",
            "reservationNumber": "F1",
            "reservationFor": {
                "@type": "Flight",
                "departureAirport": {
                    "@type": "Airport",
                    "name": a,
                    "address": {"addressCountry": ca},
                },
                "arrivalAirport": {
                    "@type": "Airport",
                    "name": b,
                    "address": {"addressCountry": cb},
                },
                "departureTime": "2026-12-10T10:00:00+01:00",
                "arrivalTime": "2026-12-10T15:30:00+00:00",
            },
        },
        (),
    )
    assert r is not None
    return r


@pytest.fixture
def world() -> dict[str, Any]:
    return {"rates": read_rates(TABLE)}


@given("a flight from Paris to Dakar")
def dakar(world: dict[str, Any]) -> None:
    world["trip"] = [flight("Paris CDG", "FR", "Dakar DSS", "SN")]


@given("the rates say 0.85 GBP for one euro")
def gbp(world: dict[str, Any]) -> None:
    assert world["rates"].per_euro("GBP") == 0.85


@when("the trip goes from France to the United Kingdom")
def london(world: dict[str, Any]) -> None:
    world["trip"] = [flight("Paris CDG", "FR", "London Heathrow", "GB")]


@given("a currency missing from the table")
def missing(world: dict[str, Any]) -> None:
    world["trip"] = [flight("Paris CDG", "FR", "Tokyo Haneda", "JP")]


def currency_fact(world: dict[str, Any]) -> str:
    [crossing] = border_crossings(world["trip"], world["rates"])
    return next(f for f in crossing.facts if f.startswith("Currency"))


@then('the border card says "Currency: XOF · 1 EUR ≈ 656 XOF"')
def xof(world: dict[str, Any]) -> None:
    assert currency_fact(world) == "Currency: XOF · 1 EUR ≈ 656 XOF"


@then('the card says "Currency: GBP · 1 GBP ≈ 1.18 EUR"')
def turned(world: dict[str, Any]) -> None:
    assert currency_fact(world) == "Currency: GBP · 1 GBP ≈ 1.18 EUR"


@then("the card says the currency only")
def only(world: dict[str, Any]) -> None:
    assert currency_fact(world) == "Currency: JPY"


# --- details ---


def test_a_cross_rate_goes_through_the_euro() -> None:
    rates = read_rates(TABLE)
    assert rate_line(rates, "GBP", "USD") == "1 GBP ≈ 1.24 USD"
    assert rate_line(rates, "EUR", "EUR") is None
    assert rate_line(rates, "EUR", "ZZZ") is None


def test_large_numbers_are_whole_and_grouped() -> None:
    rates = read_rates("currency,per_euro,date,source\nIDR,17250.5,2026-11-27,ECB\n")
    assert rate_line(rates, "EUR", "IDR") == "1 EUR ≈ 17,251 IDR"


def test_the_shipped_table_has_the_fixed_parities() -> None:
    rates = Rates.shipped()
    assert rates.per_euro("XOF") == 655.957 and rates.per_euro("XAF") == 655.957
    assert rates.per_euro("EUR") == 1.0
    assert rates.date("XOF") is None  # fixed: it does not move


def test_a_broken_table_gives_no_rate() -> None:
    rates = read_rates("currency,per_euro,date,source\nUSD,abc,2026-11-27,ECB\n")
    assert rates.per_euro("USD") is None
