"""S040a — a train found in Transitous, and its live departure, arrival and platform."""

from __future__ import annotations

import asyncio
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core.extraction import ExtractedReservation
from escale_core.importer import reservation_from_jsonld
from escale_core.sources import SOURCES, TRANSIT_LIVE
from escale_core.transitous import Live, Transitous

scenarios("S040a.feature")

DATA = Path(__file__).parent / "data" / "transitous"


def fixture(name: str) -> Any:
    return json.loads((DATA / name).read_text())


def tgv(
    number: str | None = "6613", leaves: str = "2026-12-02T11:52:00+01:00"
) -> ExtractedReservation:
    trip: dict[str, Any] = {
        "@type": "TrainTrip",
        "departureStation": {
            "@type": "TrainStation",
            "name": "Paris Gare de Lyon",
            "geo": {"@type": "GeoCoordinates", "latitude": 48.8449, "longitude": 2.3735},
        },
        "arrivalStation": {
            "@type": "TrainStation",
            "name": "Lyon Part-Dieu",
            "geo": {"@type": "GeoCoordinates", "latitude": 45.7606, "longitude": 4.8594},
        },
        "departureTime": leaves,
        "arrivalTime": "2026-12-02T13:56:00+01:00",
    }
    if number:
        trip["trainNumber"] = f"TGV INOUI {number}"
    r = reservation_from_jsonld({"@type": "TrainReservation", "reservationFor": trip}, ())
    assert r is not None
    return r


class Server:
    """Answers as api.transitous.org did on 2026-12-02 (trimmed fixtures)."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, list[str]], dict[str, str]]] = []

    def __call__(self, url: str, headers: dict[str, str]) -> Any:
        parsed = urlparse(url)
        query = parse_qs(parsed.query)
        self.calls.append((parsed.path, query, headers))
        if parsed.path.endswith("/reverse-geocode"):
            return fixture("reverse-paris-gare-de-lyon.json")
        if parsed.path.endswith("/stoptimes"):
            return fixture("stoptimes-paris-gare-de-lyon.json")
        if parsed.path.endswith("/trip"):
            return fixture("trip-tgv-6613.json")
        raise AssertionError(url)


def live(r: ExtractedReservation, server: Server, on: bool = True) -> Live:
    return asyncio.run(Transitous(server, allowed=lambda: on).live(r))


# --- scenarios ---


@given(
    "the live source is on and a booking for TGV 6613 from Paris Gare de Lyon to Lyon Part-Dieu",
    target_fixture="world",
)
def booked() -> dict[str, Any]:
    return {"server": Server(), "booking": tgv(), "on": True}


@given("the live source is off", target_fixture="world")
def off() -> dict[str, Any]:
    world: dict[str, Any] = {"server": Server(), "booking": tgv(), "on": False}
    world["live"] = live(world["booking"], world["server"], on=False)
    return world


@given(
    "the live source is on and a train Transitous does not know at that time",
    target_fixture="world",
)
def unknown() -> dict[str, Any]:
    # S090: a known number at another time is a wrong time, found; this one is no train
    booking = tgv(number="7777", leaves="2026-12-02T11:37:00+01:00")
    world: dict[str, Any] = {"server": Server(), "booking": booking, "on": True}
    world["live"] = live(world["booking"], world["server"])
    return world


@when("Transitous reports it 15 minutes late at Lyon Part-Dieu, platform E")
def reported(world: dict[str, Any]) -> None:
    world["live"] = live(world["booking"], world["server"])


@then("the train's live data says arrival expected 15 minutes late, platform E")
def late(world: dict[str, Any]) -> None:
    found: Live = world["live"]
    assert found.tracked and found.arrival is not None
    assert found.arrival.delay == timedelta(minutes=15)
    assert found.arrival.platform == "E"
    assert found.arrival.expected == datetime.fromisoformat("2026-12-02T14:11:00+01:00")
    assert found.departure is not None and found.departure.platform == "13"
    assert found.departure.delay == timedelta(0)
    assert not found.cancelled and found.real_time


@then("no request is made and the live data says the source is off")
def nothing_sent(world: dict[str, Any]) -> None:
    assert world["server"].calls == []
    assert not world["live"].tracked and world["live"].reason == "off"


@then("the live data says the line is not covered")
def not_covered(world: dict[str, Any]) -> None:
    assert not world["live"].tracked and world["live"].reason == "not covered"


# --- details ---


def test_requests_name_escale_and_ask_rail_around_the_departure() -> None:
    server = Server()
    live(tgv(), server)
    (rev, q1, h1), (stops, q2, _), (trip, q3, _) = server.calls
    assert rev.endswith("/api/v1/reverse-geocode") and q1["type"] == ["STOP"]
    assert q1["place"] == ["48.8449,2.3735"]
    assert stops.endswith("/api/v1/stoptimes") and "RAIL" in q2["mode"][0]
    assert q2["stopId"] == ["fr-horaires-sncf_FR::LMU:6451bcf0-cb0a-11e8-8bfa-f784c1c7c611:"]
    assert q2["time"] == ["2026-12-02T10:47:00Z"]
    assert trip.endswith("/api/v1/trip") and q3["tripId"][0].endswith("SN6613FERRE_13544616")
    assert (
        h1["User-Agent"].startswith("Escale/")
        and "github.com/jaegerbobomb/escale" in h1["User-Agent"]
    )


def test_a_refresh_asks_the_trip_only() -> None:
    server = Server()
    source = Transitous(server, allowed=lambda: True)
    asyncio.run(source.live(tgv()))
    asyncio.run(source.live(tgv()))
    assert [path.rsplit("/", 1)[-1] for path, _, _ in server.calls] == [
        "reverse-geocode",
        "stoptimes",
        "trip",
        "trip",
    ]


def test_without_a_train_number_the_time_alone_matches() -> None:
    found = live(tgv(number=None), Server())
    assert found.tracked and found.arrival is not None and found.arrival.platform == "E"


def test_another_number_at_that_time_is_not_my_train() -> None:
    """TGV 6613 leaves at 11:52; a booking for 9269 at 11:52 is not matched to it, but
    found at its own time (S090: a wrong booked time)."""
    server = Server()
    live(tgv(number="9269"), server)
    [trip] = [q for path, q, _ in server.calls if path.endswith("/trip")]
    assert "9269" in trip["tripId"][0] and "6613" not in trip["tripId"][0]


def test_a_network_error_says_offline() -> None:
    def down(url: str, headers: dict[str, str]) -> Any:
        raise OSError("no route")

    found = asyncio.run(Transitous(down, allowed=lambda: True).live(tgv()))
    assert not found.tracked and found.reason == "offline"


def test_a_flight_is_not_asked() -> None:
    flight = reservation_from_jsonld(
        {
            "@type": "FlightReservation",
            "reservationFor": {"@type": "Flight", "departureTime": "2026-12-02T10:00:00+01:00"},
        },
        (),
    )
    assert flight is not None
    server = Server()
    assert live(flight, server).reason == "flight"
    assert server.calls == []


def test_the_source_is_off_by_default_and_credits_transitous() -> None:
    [source] = [s for s in SOURCES if s.key == TRANSIT_LIVE]
    assert source.hosts == ("api.transitous.org",)
    assert "transitous.org/sources" in source.sends and "OpenStreetMap" in source.sends


@pytest.mark.parametrize("kind", ["BusReservation", "TrainReservation"])
def test_buses_and_trains_can_be_tracked(kind: str) -> None:
    from escale_core.transitous import trackable

    assert trackable(reservation_from_jsonld({"@type": kind}, ()))  # type: ignore[arg-type]


# --- S085: the stops between ---


def test_s085_the_stops_between_departure_and_arrival() -> None:
    from escale_core.transitous import Call, Stop

    found = live(tgv(), Server())
    utc = datetime.fromisoformat
    assert found.stops == (
        Call(
            "Le Creusot-TGV",
            Stop(
                utc("2026-12-02T12:12:00+00:00"),
                utc("2026-12-02T12:12:00+00:00"),
                "3",
                "Europe/Paris",
            ),
            "Europe/Paris",
        ),
    )


def test_a_number_only_in_the_trip_id_is_found() -> None:
    """Fix: some feeds (TER BreizhGo, seen 2026-12-26) give no trip number but the
    line's name ("Nantes - Le Croisic"); the number is only in the trip's id. The
    train was "not covered" though Transitous had it at its time."""
    trip = {
        "@type": "TrainTrip",
        "trainNumber": "TER 858099",
        "departureStation": {
            "@type": "TrainStation",
            "name": "Saint-Nazaire",
            "geo": {"@type": "GeoCoordinates", "latitude": 47.2865, "longitude": -2.2111},
        },
        "arrivalStation": {"@type": "TrainStation", "name": "La Baule-Escoublac"},
        "departureTime": "2026-12-20T22:55:00+01:00",
        "arrivalTime": "2026-12-20T23:12:00+01:00",
    }
    r = reservation_from_jsonld({"@type": "TrainReservation", "reservationFor": trip}, ())
    assert r is not None
    breizhgo = {
        "tripId": "20261220_22:13_fr-breizhgo-ter_OCESN858099F12859767",
        "tripShortName": "",
        "displayName": "Nantes - Le Croisic",
        "routeShortName": "Nantes - Le Croisic",
        "realTime": False,
        "place": {
            "name": "Gare de Saint-Nazaire",
            "scheduledDeparture": "2026-12-20T21:55:00Z",
            "departure": "2026-12-20T21:55:00Z",
            "tz": "Europe/Paris",
        },
    }
    other = {**breizhgo, "tripId": "20261220_22:13_fr-breizhgo-ter_OCESN858013F1"}

    def server(url: str, headers: dict[str, str]) -> Any:
        path = urlparse(url).path
        if path.endswith("/reverse-geocode"):
            return [
                {
                    "id": "fr-sncf:saint-nazaire",
                    "name": "Saint-Nazaire",
                    "lat": 47.2865,
                    "lon": -2.2111,
                    "type": "STOP",
                }
            ]
        if path.endswith("/stoptimes"):
            return {"stopTimes": [other, breizhgo]}
        if path.endswith("/trip"):
            assert "858099" in url
            return {"legs": []}
        raise AssertionError(url)

    asked = asyncio.run(Transitous(server, allowed=lambda: True)._trip_id(r))
    assert asked == breizhgo["tripId"]
