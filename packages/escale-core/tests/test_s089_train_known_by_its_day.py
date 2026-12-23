"""S089 — a train known only by its day, found in Transitous by its number."""

from __future__ import annotations

import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from escale_core.importer import reservation_from_jsonld
from escale_core.transitous import Live, Stop, Transitous, with_times

DATA = Path(__file__).parent / "data" / "transitous"


def fixture(name: str) -> Any:
    return json.loads((DATA / name).read_text())


def tgv(number: str | None = "08905", **trip: Any) -> Any:
    found: dict[str, Any] = {
        "@type": "TrainTrip",
        "departureDay": "2026-12-23",
        "departureStation": {
            "@type": "TrainStation",
            "name": "Paris Montparnasse Hall 1 & 2",
            "geo": {"@type": "GeoCoordinates", "latitude": 48.8393, "longitude": 2.3183},
        },
        "arrivalStation": {
            "@type": "TrainStation",
            "name": "Saint-Nazaire",
            "geo": {"@type": "GeoCoordinates", "latitude": 47.2866, "longitude": -2.2117},
        },
        **trip,
    }
    if number:
        found["trainNumber"] = number
    r = reservation_from_jsonld({"@type": "TrainReservation", "reservationFor": found}, ())
    assert r is not None
    return r


NEXT_DAY = {
    "stopTimes": [
        {
            "place": {"scheduledDeparture": "2026-12-24T04:58:00Z", "tz": "Europe/Paris"},
            "tripShortName": "8501",
            "displayName": "TGV INOUI 8501",
            "tripId": "next-day",
        }
    ],
    "nextPageCursor": "after",
}
"""The second page Transitous gave for that stop, on 2026-12-24 (its first row)."""


class Server:
    """Answers as api.transitous.org did on 2026-12-23 (trimmed fixtures)."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, list[str]]]] = []

    def __call__(self, url: str, headers: dict[str, str]) -> Any:
        parsed = urlparse(url)
        query = parse_qs(parsed.query)
        self.calls.append((parsed.path.rsplit("/", 1)[-1], query))
        endpoint = parsed.path.rsplit("/", 1)[-1]
        if endpoint == "reverse-geocode":
            return fixture("reverse-paris-montparnasse.json")
        if endpoint == "stoptimes" and "pageCursor" in query:
            return NEXT_DAY  # the day is over on the next page
        if endpoint == "stoptimes":
            return fixture("stoptimes-paris-montparnasse-long-distance.json")
        if endpoint == "trip":
            return fixture("trip-tgv-8905.json")
        raise AssertionError(url)


def live(r: Any, server: Server) -> Live:
    return asyncio.run(Transitous(server, allowed=lambda: True).live(r))


def test_found_by_its_number_on_its_day() -> None:
    server = Server()
    found = live(tgv(), server)
    assert found.tracked
    assert found.departure is not None and found.departure.scheduled == datetime.fromisoformat(
        "2026-12-23T16:34:00+00:00"
    )
    assert found.arrival is not None and found.arrival.scheduled == datetime.fromisoformat(
        "2026-12-23T19:34:00+00:00"
    )
    [stoptimes] = [q for path, q in server.calls if path == "stoptimes"]
    assert stoptimes["mode"] == ["HIGHSPEED_RAIL,LONG_DISTANCE,NIGHT_RAIL"]
    assert stoptimes["time"] == ["2026-12-22T22:00:00Z"]  # the day's start, Western Europe


def test_the_times_it_lacks_at_each_station_s_offset() -> None:
    r = tgv()
    raw = with_times(r, live(r, Server()))
    assert raw is not None
    trip = raw["reservationFor"]
    assert trip["departureTime"] == "2026-12-23T17:34:00+01:00"
    assert trip["arrivalTime"] == "2026-12-23T20:34:00+01:00"
    assert trip["departureDay"] == "2026-12-23"  # the booked day stays


def test_times_the_booking_has_are_kept() -> None:
    r = tgv(arrivalTime="2026-12-23T20:40:00+01:00")
    stop = Stop(datetime.fromisoformat("2026-12-23T16:34:00+00:00"), None, None, "Europe/Paris")
    raw = with_times(r, Live(True, departure=stop, arrival=stop))
    assert raw is not None
    assert raw["reservationFor"]["arrivalTime"] == "2026-12-23T20:40:00+01:00"
    assert with_times(r, Live(False, "not covered")) is None


def test_another_number_is_not_found_and_paging_stops_at_the_day_s_end() -> None:
    server = Server()
    found = live(tgv("9999"), server)
    assert not found.tracked and found.reason == "not covered"
    # each mode's pages until the next day, within four requests in all
    asked = [(q["mode"][0], "pageCursor" in q) for path, q in server.calls if path == "stoptimes"]
    assert asked == [
        ("HIGHSPEED_RAIL,LONG_DISTANCE,NIGHT_RAIL", False),
        ("HIGHSPEED_RAIL,LONG_DISTANCE,NIGHT_RAIL", True),
        ("RAIL", False),
        ("RAIL", True),
    ]


def test_without_a_time_or_a_number_nothing_is_asked() -> None:
    server = Server()
    found = live(tgv(None), server)
    assert not found.tracked and found.reason == "no time"
    assert server.calls == []
