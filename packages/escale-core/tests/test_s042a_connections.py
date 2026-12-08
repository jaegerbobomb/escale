"""S042a — alternative connections, behind a journey planner port (ADR-0014).

The use case and the decorators (gate, cache, rate limit, fallback) know no provider;
the Transitous adapter is tested on a real answer of its ``plan`` endpoint, saved on
2026-12-08 (Paris Gare de Lyon → Lyon Part-Dieu, trains, 9 December).
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Awaitable
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

import pytest

from escale_core.adapters.transitous_planner import TransitousPlanner
from escale_core.connections import (
    Cached,
    Fallback,
    Gated,
    Journey,
    Limited,
    PlannerBusy,
    PlannerOff,
    PlannerUnreachable,
    Query,
    Ride,
    Stop,
    alternatives,
    guarded,
    query_for,
)
from escale_core.importer import reservation_from_jsonld

PLAN = json.loads((Path(__file__).parent / "data" / "transitous-plan-paris-lyon.json").read_text())
BOOKED = datetime.fromisoformat("2026-12-09T08:00:00+01:00")


def run[T](coro: Awaitable[T]) -> T:
    return asyncio.run(coro)  # type: ignore[arg-type]


def train(**trip: Any) -> Any:
    raw = {
        "@type": "TrainReservation",
        "reservationNumber": "ABC123",
        "reservationFor": {
            "@type": "TrainTrip",
            "trainNumber": "TGV 6607",
            "departureStation": {
                "@type": "TrainStation",
                "name": "Paris Gare de Lyon",
                "geo": {"@type": "GeoCoordinates", "latitude": 48.8443, "longitude": 2.3743},
            },
            "departureTime": BOOKED.isoformat(),
            "arrivalStation": {
                "@type": "TrainStation",
                "name": "Lyon Part-Dieu",
                "geo": {"@type": "GeoCoordinates", "latitude": 45.7606, "longitude": 4.8593},
            },
            "arrivalTime": (BOOKED + timedelta(hours=2)).isoformat(),
            **trip,
        },
    }
    r = reservation_from_jsonld(raw, ())
    assert r is not None
    return r


class Fetch:
    """Transitous's answers, by endpoint; every request is kept."""

    def __init__(self, **answers: Any) -> None:
        self.answers = answers
        self.asked: list[tuple[str, dict[str, list[str]], dict[str, str]]] = []

    def __call__(self, url: str, headers: dict[str, str]) -> Any:
        parsed = urlparse(url)
        endpoint = parsed.path.rsplit("/", 1)[-1]
        self.asked.append((endpoint, parse_qs(parsed.query), headers))
        answer = self.answers[endpoint]
        if isinstance(answer, Exception):
            raise answer
        return answer


def journey(leaves: str, cancelled: bool = False) -> Journey:
    at = datetime.fromisoformat(leaves)
    ride = Ride(
        mode="train",
        name="TGV 6609",
        origin=Stop("Paris Gare de Lyon", at),
        destination=Stop("Lyon Part-Dieu", at + timedelta(hours=2)),
        cancelled=cancelled,
    )
    return Journey((ride,))


class Planner:
    """A provider that answers ``journeys`` and counts the questions."""

    def __init__(self, journeys: list[Journey] | Exception) -> None:
        self.journeys = journeys
        self.asked: list[Query] = []

    async def plan(self, query: Query) -> list[Journey]:
        self.asked.append(query)
        if isinstance(self.journeys, Exception):
            raise self.journeys
        return list(self.journeys)


class Clock:
    def __init__(self) -> None:
        self.now = BOOKED - timedelta(hours=1)

    def __call__(self) -> datetime:
        return self.now


# --- the question, from a booking ---


def test_the_question_is_the_booked_journey_from_its_time() -> None:
    query = query_for(train(), BOOKED - timedelta(hours=3))
    assert query is not None
    assert query.origin.name == "Paris Gare de Lyon"
    assert query.origin.point == (48.8443, 2.3743)
    assert query.destination.name == "Lyon Part-Dieu"
    assert query.after == BOOKED
    assert query.modes == frozenset({"train"})


def test_once_the_booked_time_is_past_the_question_starts_now() -> None:
    now = BOOKED + timedelta(minutes=40)
    query = query_for(train(), now)
    assert query is not None and query.after == now


def test_a_bus_asks_for_buses() -> None:
    raw = {
        "@type": "BusReservation",
        "reservationFor": {
            "@type": "BusTrip",
            "departureBusStop": {"@type": "BusStop", "name": "Lyon Perrache"},
            "departureTime": BOOKED.isoformat(),
            "arrivalBusStop": {"@type": "BusStop", "name": "Grenoble"},
        },
    }
    r = reservation_from_jsonld(raw, ())
    assert r is not None
    query = query_for(r, BOOKED)
    assert query is not None and query.modes == frozenset({"bus"})
    assert query.origin.point is None


def test_a_flight_has_no_alternative_connection() -> None:
    raw = {
        "@type": "FlightReservation",
        "reservationFor": {
            "@type": "Flight",
            "departureAirport": {"@type": "Airport", "iataCode": "CDG"},
            "arrivalAirport": {"@type": "Airport", "iataCode": "LHR"},
            "departureTime": BOOKED.isoformat(),
        },
    }
    r = reservation_from_jsonld(raw, ())
    assert r is not None
    assert query_for(r, BOOKED) is None


# --- the use case ---


def test_cancelled_and_earlier_journeys_are_left_out_and_the_rest_sorted() -> None:
    planner = Planner(
        [
            journey("2026-12-09T10:00:00+01:00"),
            journey("2026-12-09T08:30:00+01:00", cancelled=True),
            journey("2026-12-09T07:30:00+01:00"),
            journey("2026-12-09T09:00:00+01:00"),
        ]
    )
    found = run(alternatives(train(), planner, BOOKED - timedelta(hours=1)))
    assert found.reason is None
    assert [j.departure.isoformat() for j in found.journeys] == [
        "2026-12-09T09:00:00+01:00",
        "2026-12-09T10:00:00+01:00",
    ]


@pytest.mark.parametrize(
    ("error", "reason"),
    [(PlannerOff(), "off"), (PlannerBusy(), "busy"), (PlannerUnreachable(), "offline")],
)
def test_why_nothing_is_listed(error: Exception, reason: str) -> None:
    found = run(alternatives(train(), Planner(error), BOOKED))
    assert (found.journeys, found.reason) == ((), reason)


def test_nothing_found_is_said_apart_from_a_failure() -> None:
    found = run(alternatives(train(), Planner([]), BOOKED))
    assert (found.journeys, found.reason) == ((), None)


def test_a_flight_asks_nothing() -> None:
    raw = {"@type": "FlightReservation", "reservationFor": {"@type": "Flight"}}
    r = reservation_from_jsonld(raw, ())
    assert r is not None
    planner = Planner([])
    assert run(alternatives(r, planner, BOOKED)).reason == "not a train"
    assert planner.asked == []


def test_a_journey_reads_its_times_and_changes() -> None:
    at = datetime.fromisoformat("2026-12-09T08:00:00+01:00")
    first = Ride("train", "TER 1", Stop("A", at), Stop("B", at + timedelta(minutes=50)))
    second = Ride(
        "bus",
        "Car 2",
        Stop("B", at + timedelta(hours=1)),
        Stop("C", at + timedelta(hours=1, minutes=37)),
    )
    j = Journey((first, second))
    assert (j.departure, j.arrival) == (at, at + timedelta(hours=1, minutes=37))
    assert j.duration == timedelta(hours=1, minutes=37)
    assert j.changes == 1
    assert not j.cancelled


# --- the decorators: no provider in them ---


def test_the_gate_asks_nothing_while_the_source_is_off() -> None:
    inner = Planner([journey("2026-12-09T09:00:00+01:00")])
    on = False
    gated = Gated(inner, allowed=lambda: on)
    with pytest.raises(PlannerOff):
        run(gated.plan(Query.__new__(Query)))
    assert inner.asked == []
    on = True
    query = query_for(train(), BOOKED)
    assert query is not None
    assert len(run(gated.plan(query))) == 1


def test_the_cache_answers_the_same_question_again() -> None:
    clock = Clock()
    inner = Planner([journey("2026-12-09T09:00:00+01:00")])
    cached = Cached(inner, clock=clock, keep=timedelta(minutes=2))
    query = query_for(train(), BOOKED)
    assert query is not None
    run(cached.plan(query))
    run(cached.plan(query))
    assert len(inner.asked) == 1
    clock.now += timedelta(minutes=3)
    run(cached.plan(query))
    assert len(inner.asked) == 2


def test_the_limit_refuses_without_asking() -> None:
    clock = Clock()
    inner = Planner([])
    limited = Limited(inner, clock=clock, at_most=2, per=timedelta(minutes=1))
    query = query_for(train(), BOOKED)
    assert query is not None
    run(limited.plan(query))
    run(limited.plan(query))
    with pytest.raises(PlannerBusy):
        run(limited.plan(query))
    assert len(inner.asked) == 2
    clock.now += timedelta(seconds=61)
    run(limited.plan(query))
    assert len(inner.asked) == 3


def test_the_fallback_asks_the_next_provider() -> None:
    down = Planner(PlannerUnreachable())
    other = Planner([journey("2026-12-09T09:00:00+01:00")])
    query = query_for(train(), BOOKED)
    assert query is not None
    assert len(run(Fallback(down, other).plan(query))) == 1
    with pytest.raises(PlannerBusy):
        run(Fallback(Planner(PlannerUnreachable()), Planner(PlannerBusy())).plan(query))


# --- the Transitous adapter ---


def test_transitous_journeys_from_its_plan() -> None:
    fetch = Fetch(plan=PLAN)
    query = query_for(train(), BOOKED)
    assert query is not None
    found = run(TransitousPlanner(fetch=fetch).plan(query))
    [(endpoint, asked, headers)] = fetch.asked
    assert endpoint == "plan"
    assert asked["fromPlace"] == ["48.8443,2.3743"]
    assert asked["toPlace"] == ["45.7606,4.8593"]
    assert asked["time"] == ["2026-12-09T07:00:00Z"]
    assert asked["transitModes"] == ["RAIL"]
    assert headers["User-Agent"].startswith("Escale/")
    assert len(found) == 3
    second = found[1]
    [ride] = second.rides  # the walks to and from the platforms are left out
    assert ride.name == "TGV INOUI 6607"
    assert ride.mode == "train"
    assert ride.origin.name == "Paris Gare de Lyon Hall 1 - 2"
    assert ride.origin.at == datetime.fromisoformat("2026-12-09T08:00:00+00:00")
    assert ride.destination.name == "Lyon Part Dieu"
    assert second.changes == 0
    assert not second.cancelled


def test_transitous_finds_a_station_without_coordinates_by_name() -> None:
    fetch = Fetch(
        geocode=[{"id": "x", "name": "Paris Gare de Lyon", "lat": 48.84, "lon": 2.37}],
        plan=PLAN,
    )
    r = train(departureStation={"@type": "TrainStation", "name": "Paris Gare de Lyon"})
    query = query_for(r, BOOKED)
    assert query is not None
    run(TransitousPlanner(fetch=fetch).plan(query))
    assert [e for e, _, _ in fetch.asked] == ["geocode", "plan"]
    assert fetch.asked[1][1]["fromPlace"] == ["48.8400,2.3700"]


def test_transitous_unreachable_or_refusing() -> None:
    query = query_for(train(), BOOKED)
    assert query is not None
    with pytest.raises(PlannerUnreachable):
        run(TransitousPlanner(fetch=Fetch(plan=OSError("ConnectError"))).plan(query))
    busy = OSError("HTTPStatusError: Client error '429 Too Many Requests'")
    with pytest.raises(PlannerBusy):
        run(TransitousPlanner(fetch=Fetch(plan=busy)).plan(query))
    with pytest.raises(PlannerUnreachable):
        run(TransitousPlanner(fetch=Fetch(plan={"unexpected": True})).plan(query))


def test_the_app_asks_through_the_gate_the_cache_and_the_limit() -> None:
    """``guarded`` (ADR-0014): off asks nothing; the same question within a minute is
    answered once; the cache costs no request against the limit."""
    clock = Clock()
    on = [False]
    inner = Planner([journey("2026-12-09T09:00:00+01:00")])
    planner = guarded(inner, allowed=lambda: on[0], clock=clock)
    query = query_for(train(), clock())
    assert query is not None
    with pytest.raises(PlannerOff):
        run(planner.plan(query))
    assert inner.asked == []
    on[0] = True
    for _ in range(10):
        run(planner.plan(query))
    assert len(inner.asked) == 1


def test_the_same_minute_is_the_same_question() -> None:
    late = BOOKED + timedelta(minutes=5, seconds=7)
    assert query_for(train(), late) == query_for(train(), late + timedelta(seconds=40))
