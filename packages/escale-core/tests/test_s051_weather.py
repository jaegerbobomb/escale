"""S051 — the weather of a trip's places, from MET Norway, only once the user turned the
source on."""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC, date, datetime, timedelta
from email.utils import format_datetime
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core import http
from escale_core.importer import reservation_from_jsonld
from escale_core.sources import WEATHER, SourceOff
from escale_core.weather import (
    KEEP_S,
    DayWeather,
    MetNorway,
    day_weather,
    hours,
    trip_weather,
)

scenarios("S051.feature")

PARIS = ZoneInfo("Europe/Paris")
NOW = datetime(2026, 7, 7, 9, 0, tzinfo=PARIS)
LYON = (45.7605, 4.8597)


def answer(start: datetime, days: int = 9, base: float = 12.0) -> dict[str, Any]:
    """An answer in Locationforecast 2.0's ``compact`` form: hourly, from ``start``."""
    series = []
    for h in range(days * 24):
        at = start.astimezone(UTC) + timedelta(hours=h)
        local = at.astimezone(PARIS).hour
        series.append(
            {
                "time": at.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "data": {
                    "instant": {"details": {"air_temperature": base + local / 2}},
                    "next_1_hours": {
                        "summary": {"symbol_code": "rain" if local < 12 else "clearsky_day"}
                    },
                },
            }
        )
    return {"type": "Feature", "properties": {"timeseries": series}}


class Fetch:
    def __init__(self, start: datetime = NOW) -> None:
        self.calls: list[tuple[str, dict[str, str]]] = []
        self.start = start

    def __call__(self, url: str, headers: dict[str, str]) -> Any:
        self.calls.append((url, headers))
        return answer(self.start)


def train_to_lyon(arrives: datetime) -> Any:
    r = reservation_from_jsonld(
        {
            "@type": "TrainReservation",
            "reservationNumber": "T1",
            "reservationFor": {
                "@type": "TrainTrip",
                "departureStation": {"@type": "TrainStation", "name": "Paris Gare de Lyon"},
                "arrivalStation": {
                    "@type": "TrainStation",
                    "name": "Lyon Part-Dieu",
                    "geo": {"@type": "GeoCoordinates", "latitude": LYON[0], "longitude": LYON[1]},
                },
                "departureTime": (arrives - timedelta(hours=2)).isoformat(),
                "arrivalTime": arrives.isoformat(),
            },
        },
        (),
    )
    assert r is not None
    return r


def run(on: bool, arrives: datetime, fetch: Fetch) -> list[tuple[Any, DayWeather]]:
    met = MetNorway(fetch, allowed=lambda: on)
    return asyncio.run(trip_weather([train_to_lyon(arrives)], met, NOW))


@pytest.fixture
def world() -> dict[str, Any]:
    return {"fetch": Fetch()}


@given("the weather source is on and an arrival in Lyon tomorrow")
def on_tomorrow(world: dict[str, Any]) -> None:
    world["found"] = run(True, NOW + timedelta(days=1, hours=6), world["fetch"])


@given("the weather source is off and an arrival in Lyon tomorrow")
def off_tomorrow(world: dict[str, Any]) -> None:
    world["found"] = run(False, NOW + timedelta(days=1, hours=6), world["fetch"])


@given("the weather source is on and an arrival in Lyon in three weeks")
def on_later(world: dict[str, Any]) -> None:
    world["found"] = run(True, NOW + timedelta(days=21), world["fetch"])


@then("the arrival card shows tomorrow's forecast for Lyon")
def shown(world: dict[str, Any]) -> None:
    [(r, weather)] = world["found"]
    assert r.reference == "T1"
    assert (weather.low, weather.high) == (12.0, 23.5)  # 00:00 and 23:00, local
    assert weather.symbol == "clearsky_day"  # at 15:00, its time
    [(url, headers)] = world["fetch"].calls
    assert url.startswith("https://api.met.no/weatherapi/locationforecast/2.0/compact?")
    assert "lat=45.7605" in url and "lon=4.8597" in url
    assert headers["User-Agent"].startswith("Escale/")


@then("no request is made and the card shows no forecast")
def off(world: dict[str, Any]) -> None:
    assert world["found"] == [] and world["fetch"].calls == []


@then("the card shows no forecast")
def nothing(world: dict[str, Any]) -> None:
    assert world["found"] == []


# --- details ---


def test_coordinates_are_sent_with_four_decimals_and_cached() -> None:
    fetch = Fetch()
    met = MetNorway(fetch, allowed=lambda: True)
    asyncio.run(met.forecast(45.760512345, 4.859712345))
    asyncio.run(met.forecast(45.76051, 4.85971))
    [(url, _)] = fetch.calls
    assert "lat=45.7605&lon=4.8597" in url


def test_off_refuses_before_any_request() -> None:
    fetch = Fetch()
    with pytest.raises(SourceOff):
        asyncio.run(MetNorway(fetch, allowed=lambda: False).forecast(*LYON))
    assert fetch.calls == []


def test_a_day_outside_the_answer_has_no_weather() -> None:
    found = hours(answer(NOW, days=2))
    assert day_weather(found, date(2026, 7, 20), PARIS, None) is None
    assert day_weather(found, date(2026, 7, 8), PARIS, None) is not None


def test_an_odd_answer_gives_no_hours() -> None:
    assert hours({"properties": {}}) == []
    assert hours({"properties": {"timeseries": [{"time": "nope", "data": {}}]}}) == []


def test_the_text_of_a_day() -> None:
    assert DayWeather(13.6, 22.4, "rain").text == "14–22 °C"
    assert DayWeather(-0.4, 0.4, None).text == "0 °C"


def test_requests_go_through_the_stack_nextcloud_uses(monkeypatch: pytest.MonkeyPatch) -> None:
    """On Android, urllib finds no certificate store; niquests (Nextcloud's HTTP client,
    through caldav) does. Weather and OpenStreetMap use it too."""
    import escale_core.http
    from escale_core.osm import Nominatim

    seen: list[str] = []

    def get_json(url: str, headers: dict[str, str], data: bytes | None = None) -> Any:
        seen.append(url)
        return answer(NOW) if "met.no" in url else []

    def get(url: str, headers: dict[str, str]) -> http.Answer:
        return http.Answer(200, {}, get_json(url, headers))

    monkeypatch.setattr(escale_core.http, "get_json", get_json)
    monkeypatch.setattr(escale_core.http, "get", get)  # weather reads status and headers
    asyncio.run(MetNorway(allowed=lambda: True).forecast(*LYON))

    async def no_wait(_: float) -> None:
        return None

    asyncio.run(Nominatim(sleep=no_wait).search("Hôtel du Nord", "Paris"))
    assert [u.split("?")[0] for u in seen] == [
        "https://api.met.no/weatherapi/locationforecast/2.0/compact",
        "https://nominatim.openstreetmap.org/search",
    ]


def test_the_places_a_trip_would_ask_for() -> None:
    from escale_core.weather import weather_places

    soon = train_to_lyon(NOW + timedelta(days=1))
    later = train_to_lyon(NOW + timedelta(days=21))
    assert [r.reference for r, *_ in weather_places([soon, later], NOW)] == ["T1"]


# --- MET Norway's terms, as revised on 2026-11-05 (ADR-0011) ---


class Revalidating:
    """A server that answers 304 to a matching If-Modified-Since, as MET Norway does."""

    def __init__(self, status: int = 200, expires_in: int = 1800) -> None:
        self.calls: list[dict[str, str]] = []
        self.status, self.expires_in = status, expires_in

    def __call__(self, url: str, headers: dict[str, str]) -> http.Answer:
        self.calls.append(headers)
        sent = "Wed, 02 Dec 2026 00:00:00 GMT"
        if headers.get("If-Modified-Since") == sent:
            return http.Answer(304, {}, None)
        stamp = {
            "Last-Modified": sent,
            "Date": "Wed, 02 Dec 2026 00:00:00 GMT",
            "Expires": format_datetime(
                datetime(2026, 12, 2, tzinfo=UTC) + timedelta(seconds=self.expires_in),
                usegmt=True,
            ),
        }
        return http.Answer(self.status, stamp, answer(NOW))


def test_a_kept_answer_is_checked_with_if_modified_since() -> None:
    server = Revalidating()
    clock = [0.0]
    met = MetNorway(server, allowed=lambda: True, now=lambda: clock[0])
    first = asyncio.run(met.forecast(*LYON))
    clock[0] = KEEP_S + 1
    again = asyncio.run(met.forecast(*LYON))
    assert "If-Modified-Since" not in server.calls[0]
    assert server.calls[1]["If-Modified-Since"] == "Wed, 02 Dec 2026 00:00:00 GMT"
    assert again == first  # 304: the kept forecast, not an empty one
    clock[0] = KEEP_S + 2
    asyncio.run(met.forecast(*LYON))
    assert len(server.calls) == 2  # kept again for an hour after the 304


def test_no_request_before_expires_when_it_is_later_than_an_hour() -> None:
    server = Revalidating(expires_in=3 * 3600)
    clock = [0.0]
    met = MetNorway(server, allowed=lambda: True, now=lambda: clock[0])
    asyncio.run(met.forecast(*LYON))
    clock[0] = 2 * 3600
    asyncio.run(met.forecast(*LYON))
    assert len(server.calls) == 1


def test_a_deprecated_product_is_logged(caplog: pytest.LogCaptureFixture) -> None:
    """203 instead of 200: the product is deprecated and will end; the terms ask to log it."""
    met = MetNorway(Revalidating(status=203), allowed=lambda: True)
    with caplog.at_level(logging.WARNING, logger="escale_core.weather"):
        found = asyncio.run(met.forecast(*LYON))
    assert found  # still used until it ends
    assert any("deprecated" in r.message for r in caplog.records)


def test_the_source_credits_met_norway_with_a_link_to_the_licence() -> None:
    from escale_core.sources import SOURCES

    [met] = [s for s in SOURCES if s.key == WEATHER]
    said = met.sends
    assert "CC BY 4.0" in said and "creativecommons.org/licenses/by/4.0" in said


@given("a forecast received for Lyon", target_fixture="world")
def received() -> dict[str, Any]:
    server, clock = Revalidating(), [0.0]
    met = MetNorway(server, allowed=lambda: True, now=lambda: clock[0])
    first = asyncio.run(met.forecast(*LYON))
    return {"server": server, "clock": clock, "met": met, "first": first}


@when("the trip is shown again more than an hour later")
def later(world: dict[str, Any]) -> None:
    world["clock"][0] = KEEP_S + 60
    world["again"] = asyncio.run(world["met"].forecast(*LYON))


@then('Escale asks MET Norway with "If-Modified-Since" and keeps the forecast on a 304')
def revalidated(world: dict[str, Any]) -> None:
    assert "If-Modified-Since" in world["server"].calls[-1]
    assert world["again"] == world["first"] != []
