"""S037 — travel statistics per year, computed locally as KDE Itinerary does."""

from __future__ import annotations

from typing import Any

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from escale_core.extraction import ExtractedReservation
from escale_core.importer import reservation_from_jsonld
from escale_core.statistics import EMISSIONS, Summary, summary, years
from escale_core.trips import group

scenarios("S037.feature")

PARIS = {"latitude": 48.8809, "longitude": 2.3553, "country": "FR"}
LONDON = {"latitude": 51.5319, "longitude": -0.1263, "country": "GB"}
LYON = {"latitude": 45.7606, "longitude": 4.8594, "country": "FR"}


def _place(kind: str, name: str, where: dict[str, Any] | None) -> dict[str, Any]:
    place: dict[str, Any] = {"@type": kind, "name": name}
    if where is not None:
        place["geo"] = {
            "@type": "GeoCoordinates",
            "latitude": where["latitude"],
            "longitude": where["longitude"],
        }
        place["address"] = {"@type": "PostalAddress", "addressCountry": where["country"]}
    return place


def train(
    ref: str, day: str, a: dict[str, Any] | None, b: dict[str, Any] | None, **extra: Any
) -> ExtractedReservation:
    r = reservation_from_jsonld(
        {
            "@type": "TrainReservation",
            "reservationNumber": ref,
            "reservationFor": {
                "@type": "TrainTrip",
                "departureStation": _place("TrainStation", f"From {ref}", a),
                "arrivalStation": _place("TrainStation", f"To {ref}", b),
                "departureTime": f"{day}T08:00:00+01:00",
                "arrivalTime": f"{day}T11:00:00+01:00",
            },
            **extra,
        },
        (),
    )
    assert r is not None
    return r


def flight(ref: str, day: str, a: dict[str, Any], b: dict[str, Any]) -> ExtractedReservation:
    r = reservation_from_jsonld(
        {
            "@type": "FlightReservation",
            "reservationNumber": ref,
            "reservationFor": {
                "@type": "Flight",
                "departureAirport": _place("Airport", "CDG", a),
                "arrivalAirport": _place("Airport", "LHR", b),
                "departureTime": f"{day}T08:00:00+01:00",
                "arrivalTime": f"{day}T09:00:00+00:00",
            },
        },
        (),
    )
    assert r is not None
    return r


def hotel(ref: str, start: str, end: str, country: str = "GB") -> ExtractedReservation:
    r = reservation_from_jsonld(
        {
            "@type": "LodgingReservation",
            "reservationNumber": ref,
            "reservationFor": {
                "@type": "LodgingBusiness",
                "name": "Hotel",
                "address": {
                    "@type": "PostalAddress",
                    "addressLocality": "London",
                    "addressCountry": country,
                },
            },
            "checkinTime": f"{start}T15:00:00+00:00",
            "checkoutTime": f"{end}T11:00:00+00:00",
        },
        (),
    )
    assert r is not None
    return r


@pytest.fixture
def world() -> dict[str, Any]:
    return {"reservations": [], "year": None}


@given("two train trips and one flight in 2026")
def two_trains_one_flight(world: dict[str, Any]) -> None:
    world["reservations"] += [
        train("T1", "2026-03-02", PARIS, LYON),
        train("T2", "2026-05-10", LYON, PARIS),
        flight("F1", "2026-07-08", PARIS, LONDON),
    ]
    world["year"] = 2026


@then("the 2026 statistics show the distance by mode and a CO₂ estimate")
def year_summary(world: dict[str, Any]) -> None:
    stats = summary(group(world["reservations"]), 2026)
    by_mode = {m.mode: m for m in stats.modes}
    assert by_mode["train"].journeys == 2 and by_mode["flight"].journeys == 1
    assert by_mode["train"].km == pytest.approx(2 * 392, rel=0.02)  # Paris – Lyon
    assert by_mode["flight"].km == pytest.approx(344, rel=0.02)  # Paris – London
    assert by_mode["flight"].co2_kg == pytest.approx(by_mode["flight"].km * 0.285)
    assert stats.co2_kg == pytest.approx(sum(m.co2_kg for m in stats.modes))


@given("a trip in 2025 and a trip in 2026")
def two_years(world: dict[str, Any]) -> None:
    world["reservations"] += [
        train("T1", "2025-03-02", PARIS, LYON),
        train("T2", "2026-03-02", PARIS, LONDON),
    ]


@when(parsers.parse("the user picks {year:d}"))
def pick(world: dict[str, Any], year: int) -> None:
    world["year"] = year


@then("only the 2025 trip is counted")
def only_2025(world: dict[str, Any]) -> None:
    stats = summary(group(world["reservations"]), world["year"])
    assert stats.trips == 1
    assert stats.km == pytest.approx(392, rel=0.02)


# --- details ---


def test_the_factors_are_kde_itinerary_s() -> None:
    assert EMISSIONS == {"flight": 285, "train": 14, "bus": 68, "car": 158, "boat": 113}


def test_nights_and_countries() -> None:
    trips = group(
        [
            flight("F1", "2026-07-08", PARIS, LONDON),
            hotel("H1", "2026-07-08", "2026-07-11"),
        ]
    )
    stats = summary(trips, 2026)
    assert stats.nights == 3
    assert stats.countries == ("FR", "GB")
    assert stats.trips == 1


def test_a_journey_without_coordinates_counts_but_adds_no_distance() -> None:
    stats = summary(group([train("T1", "2026-03-02", None, None)]), 2026)
    [mode] = stats.modes
    assert (mode.journeys, mode.km, mode.unknown) == (1, 0, 1)
    assert stats.unknown == 1


def test_cancelled_bookings_do_not_count() -> None:
    cancelled = train(
        "T1",
        "2026-03-02",
        PARIS,
        LYON,
        reservationStatus="http://schema.org/ReservationCancelled",
    )
    stats = summary(group([cancelled, train("T2", "2026-05-02", PARIS, LYON)]), 2026)
    assert [m.journeys for m in stats.modes] == [1]


def test_all_years_and_the_list_of_years() -> None:
    trips = group([train("T1", "2025-03-02", PARIS, LYON), train("T2", "2026-03-02", PARIS, LYON)])
    assert years(trips) == [2026, 2025]
    everything: Summary = summary(trips, None)
    assert everything.trips == 2 and everything.year is None
    assert everything.km == pytest.approx(2 * 392, rel=0.02)


def test_an_outing_is_not_a_trip() -> None:
    show = reservation_from_jsonld(
        {
            "@type": "EventReservation",
            "reservationFor": {
                "@type": "Event",
                "name": "Concert",
                "startDate": "2026-04-02T20:00:00+02:00",
            },
        },
        (),
    )
    assert show is not None
    stats = summary(group([show]), 2026)
    assert stats.trips == 0 and stats.modes == ()


def test_a_country_written_in_another_language_is_counted_once() -> None:
    """Seen on a phone (2026-12-29): bookings in other languages gave "Sénégal",
    "Senegal" and "SN", which made three countries instead of one."""
    from escale_core import i18n

    i18n.use(None)  # English: "Sénégal" is not in English nor in the user's language
    trips = group(
        [
            hotel("H1", "2025-02-01", "2025-02-03", country="Sénégal"),
            hotel("H2", "2025-02-03", "2025-02-05", country="Senegal"),
            hotel("H3", "2025-02-05", "2025-02-07", country="SN"),
            hotel("H4", "2025-02-07", "2025-02-08", country="Deutschland"),
        ]
    )
    assert summary(trips, None).countries == ("DE", "SN")
