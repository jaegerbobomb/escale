"""S087 — the home country: the trip's first border from home, the chargers from home."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from escale_core.countries import border_crossings, countries, country, from_locale
from escale_core.importer import reservation_from_jsonld
from escale_core.rates import Rates
from escale_core.settings import SettingsFile


def booking(raw: dict[str, Any]) -> Any:
    r = reservation_from_jsonld(raw, ())
    assert r is not None
    return r


def station(town: str, code: str) -> dict[str, Any]:
    address = {"@type": "PostalAddress", "addressLocality": town, "addressCountry": code}
    return {"@type": "TrainStation", "name": town, "address": address}


def train(a: str, ca: str, b: str, cb: str) -> Any:
    return booking(
        {
            "@type": "TrainReservation",
            "reservationNumber": "T1",
            "reservationFor": {
                "@type": "TrainTrip",
                "departureStation": station(a, ca),
                "arrivalStation": station(b, cb),
                "departureTime": "2026-07-08T08:00:00+02:00",
                "arrivalTime": "2026-07-08T12:00:00+02:00",
            },
        }
    )


def london_stay() -> Any:
    return booking(
        {
            "@type": "LodgingReservation",
            "reservationNumber": "H1",
            "checkinTime": "2026-07-08T15:00:00+01:00",
            "checkoutTime": "2026-07-10T11:00:00+01:00",
            "reservationFor": {
                "@type": "LodgingBusiness",
                "name": "Old Town Rooms",
                "address": {
                    "@type": "PostalAddress",
                    "addressLocality": "London",
                    "addressCountry": "GB",
                },
            },
        }
    )


def crossings(reservations: Any, home: str | None) -> Any:
    return border_crossings(reservations, Rates({}), country(home) if home else None)


def test_flying_from_home_enters_the_first_country() -> None:
    [uk] = crossings([london_stay()], "FR")
    assert uk.title == "Entering United Kingdom"
    assert uk.facts == (
        "Currency: GBP",
        "Plugs: type G; C and E need an adapter",
        "Traffic drives on the left",
    )


def test_without_home_a_trip_abroad_has_no_first_card() -> None:
    assert crossings([london_stay()], None) == []


def test_a_trip_at_home_has_no_card() -> None:
    assert crossings([train("Paris", "FR", "Lyon", "FR")], "FR") == []


def test_the_chargers_come_from_home() -> None:
    trip = [train("Geneva", "CH", "Milan", "IT")]
    [italy] = crossings(trip, None)
    assert "Plugs: types C, F and L; J needs an adapter" in italy.facts
    switzerland, italy = crossings(trip, "FR")
    assert switzerland.country.code == "CH"
    assert italy.facts == ("Currency: EUR",)  # French plugs fit; the currency is from CHF


@pytest.mark.parametrize(
    ("locale", "code"),
    [
        ("fr_FR.UTF-8", "FR"),
        ("en-GB", "GB"),
        ("de_CH@euro", "CH"),
        ("C", None),
        (None, None),
        ("pt", None),
    ],
)
def test_the_device_region_as_a_first_guess(locale: str | None, code: str | None) -> None:
    found = from_locale(locale)
    assert (found.code if found else None) == code


def test_every_country_by_name() -> None:
    """By name, accents aside since S097: "Åland" among the A."""
    names = [c.name for c in countries()]
    assert "France" in names
    assert names.index("Afghanistan") < names.index("Åland") < names.index("Albania")


def test_kept_on_the_device(tmp_path: Path) -> None:
    settings = SettingsFile(tmp_path / "settings.json")
    assert settings.home_country() is None
    settings.save_home_country("PT")
    assert SettingsFile(tmp_path / "settings.json").home_country() == "PT"


def test_the_device_region_from_lang(monkeypatch: pytest.MonkeyPatch) -> None:
    from escale_core.countries import device_country

    assert device_country() is None
    monkeypatch.setenv("LANG", "pt_PT.UTF-8")
    found = device_country()
    assert found is not None and found.code == "PT"
    monkeypatch.setenv("LC_ALL", "de_DE.UTF-8")  # LC_ALL wins
    found = device_country()
    assert found is not None and found.code == "DE"
