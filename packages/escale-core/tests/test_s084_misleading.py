"""S084 — airports and ports far from the city their name suggests."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from escale_core.importer import reservation_from_jsonld
from escale_core.misleading import (
    Misleading,
    always,
    for_trip,
    misleading,
    shown,
    warnings_of,
)
from escale_core.settings import SettingsFile


def booking(raw: dict[str, Any]) -> Any:
    r = reservation_from_jsonld(raw, ())
    assert r is not None
    return r


def flight(departs: str = "CDG", arrives: str = "BVA") -> Any:
    return booking(
        {
            "@type": "FlightReservation",
            "reservationNumber": "F1",
            "reservationFor": {
                "@type": "Flight",
                "flightNumber": "8312",
                "airline": {"@type": "Airline", "iataCode": "FR"},
                "departureAirport": {"@type": "Airport", "iataCode": departs},
                "departureTime": "2026-12-10T13:15:00+01:00",
                "arrivalAirport": {"@type": "Airport", "iataCode": arrives},
            },
        }
    )


@pytest.mark.parametrize(
    ("code", "city", "km"),
    [
        ("BVA", "Paris", 70),
        ("CRL", "Brussels", 45),
        ("HHN", "Frankfurt", 105),
        ("NRN", "Düsseldorf", 60),
    ],
)
def test_each_airport_of_the_list_with_its_distance(code: str, city: str, km: int) -> None:
    found = misleading({"@type": "Airport", "iataCode": code})
    assert found is not None
    assert (found.key, found.city, found.km) == (code, city, km)


def test_the_booking_s_own_position_wins() -> None:
    found = misleading(
        {"iataCode": "bva", "geo": {"latitude": 48.8566, "longitude": 2.3522}, "name": "X"}
    )
    assert found is not None
    assert found.km == 0


def test_any_other_airport_is_not_warned_about() -> None:
    assert misleading({"@type": "Airport", "iataCode": "CDG"}) is None
    assert misleading({"@type": "Airport", "name": "Beauvais"}) is None
    assert misleading(None) is None


def test_tanger_med_by_its_name() -> None:
    found = misleading({"@type": "BoatTerminal", "name": "Tanger Med Passagers"})
    assert found == Misleading("Tanger Med Passagers", "Tanger Med Passagers", "Tangier", 35)


def test_the_text_says_as_the_crow_flies() -> None:
    [warning] = warnings_of(flight())
    assert warning.text() == (
        "Beauvais-Tillé Airport (BVA) is about 70 km from Paris as the crow flies."
        " Plan the way there."
    )


def test_a_flight_departure_first_then_arrival() -> None:
    assert [w.key for w in warnings_of(flight("CRL", "BVA"))] == ["CRL", "BVA"]
    assert warnings_of(flight("CDG", "LYS")) == []


def test_a_ferry_from_tanger_med() -> None:
    ferry = booking(
        {
            "@type": "BoatReservation",
            "reservationNumber": "B1",
            "reservationFor": {
                "@type": "BoatTrip",
                "departureBoatTerminal": {"@type": "BoatTerminal", "name": "Tanger Med"},
                "departureTime": "2026-12-10T13:15:00+01:00",
                "arrivalBoatTerminal": {"@type": "BoatTerminal", "name": "Algeciras"},
            },
        }
    )
    assert [w.city for w in warnings_of(ferry)] == ["Tangier"]


def test_a_train_has_none() -> None:
    train = booking(
        {
            "@type": "TrainReservation",
            "reservationFor": {
                "@type": "TrainTrip",
                "departureStation": {"@type": "TrainStation", "name": "BVA"},
                "departureTime": "2026-12-10T13:15:00+01:00",
            },
        }
    )
    assert warnings_of(train) == []


def test_ignored_for_a_trip_is_still_shown_in_another() -> None:
    [warning] = warnings_of(flight())
    ignored = for_trip(warning, ["a", "b"])
    assert not shown(warning, ["a", "b"], ignored)
    assert not shown(warning, ["b", "c"], ignored)  # the same trip, one booking more
    assert shown(warning, ["d"], ignored)


def test_ignored_always_is_shown_nowhere() -> None:
    [warning] = warnings_of(flight())
    assert not shown(warning, ["d"], frozenset({always(warning)}))
    assert shown(warning, ["d"], frozenset({"always:CRL"}))


def test_the_ignores_are_kept_on_the_device(tmp_path: Path) -> None:
    settings = SettingsFile(tmp_path / "settings.json")
    assert settings.ignored() == frozenset()
    settings.save_option("x", True)
    settings.save_ignored(frozenset({"always:BVA", "trip:a:CRL"}))
    again = SettingsFile(tmp_path / "settings.json")
    assert again.ignored() == {"always:BVA", "trip:a:CRL"}
    assert again.option("x", False)
