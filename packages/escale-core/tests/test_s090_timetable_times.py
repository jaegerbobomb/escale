"""S090 — the timetable's times, when a booking's are not theirs."""

from __future__ import annotations

import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from escale_core.importer import reservation_from_jsonld
from escale_core.transitous import Live, Stop, Transitous, timetable_differs, with_timetable

DATA = Path(__file__).parent / "data" / "transitous"
AT = datetime.fromisoformat


def tgv(leaves: str, arrives: str) -> Any:
    r = reservation_from_jsonld(
        {
            "@type": "TrainReservation",
            "reservationFor": {
                "@type": "TrainTrip",
                "trainNumber": "TGV INOUI 8905",
                "departureStation": {
                    "@type": "TrainStation",
                    "name": "Paris Montparnasse",
                    "geo": {"@type": "GeoCoordinates", "latitude": 48.8393, "longitude": 2.3183},
                },
                "arrivalStation": {
                    "@type": "TrainStation",
                    "name": "Saint-Nazaire",
                    "geo": {"@type": "GeoCoordinates", "latitude": 47.2866, "longitude": -2.2117},
                },
                "departureTime": leaves,
                "arrivalTime": arrives,
            },
        },
        (),
    )
    assert r is not None
    return r


class Server:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def __call__(self, url: str, headers: dict[str, str]) -> Any:
        endpoint = urlparse(url).path.rsplit("/", 1)[-1]
        self.calls.append(endpoint)
        if "pageCursor" in url:
            return {"stopTimes": []}
        name = {
            "reverse-geocode": "reverse-paris-montparnasse.json",
            "stoptimes": "stoptimes-paris-montparnasse-long-distance.json",
            "trip": "trip-tgv-8905.json",
        }[endpoint]
        return json.loads((DATA / name).read_text())


def live(r: Any, server: Server | None = None) -> Live:
    return asyncio.run(Transitous(server or Server(), allowed=lambda: True).live(r))


def test_a_wrong_departure_is_found_on_its_day_and_the_timetable_offered() -> None:
    r = tgv("2026-12-23T17:30:00+01:00", "2026-12-23T20:30:00+01:00")
    found = live(r)
    assert found.tracked
    assert timetable_differs(r, found) == (
        AT("2026-12-23T17:34:00+01:00"),
        AT("2026-12-23T20:34:00+01:00"),
    )


def test_a_wrong_arrival_only_is_offered_too() -> None:
    r = tgv("2026-12-23T17:34:00+01:00", "2026-12-23T20:00:00+01:00")
    found = live(r)
    times = timetable_differs(r, found)
    assert times is not None and times[1] == AT("2026-12-23T20:34:00+01:00")


def test_right_times_offer_nothing_and_a_delay_is_not_a_wrong_time() -> None:
    r = tgv("2026-12-23T17:34:00+01:00", "2026-12-23T20:34:00+01:00")
    assert timetable_differs(r, live(r)) is None
    late = Stop(
        AT("2026-12-23T16:34:00+00:00"), AT("2026-12-23T16:50:00+00:00"), "4", "Europe/Paris"
    )
    on_time = Stop(
        AT("2026-12-23T19:34:00+00:00"), AT("2026-12-23T19:50:00+00:00"), None, "Europe/Paris"
    )
    assert timetable_differs(r, Live(True, departure=late, arrival=on_time)) is None


def test_use_these_times_writes_both() -> None:
    r = tgv("2026-12-23T17:30:00+01:00", "2026-12-23T20:30:00+01:00")
    raw = with_timetable(r, live(r))
    assert raw is not None
    assert raw["reservationFor"]["departureTime"] == "2026-12-23T17:34:00+01:00"
    assert raw["reservationFor"]["arrivalTime"] == "2026-12-23T20:34:00+01:00"


def test_a_number_not_on_its_day_is_looked_for_once_per_run() -> None:
    server = Server()
    transitous = Transitous(server, allowed=lambda: True)
    r = tgv("2026-12-23T17:30:00+01:00", "2026-12-23T20:30:00+01:00")
    other = reservation_from_jsonld(
        {**r.raw, "reservationFor": {**r.raw["reservationFor"], "trainNumber": "TGV 7777"}}, ()
    )
    assert other is not None
    first = asyncio.run(transitous.live(other))
    asked = len(server.calls)
    second = asyncio.run(transitous.live(other))
    assert first.reason == second.reason == "not covered"
    assert len(server.calls) - asked == 2  # the exact time again, not the day's pages
