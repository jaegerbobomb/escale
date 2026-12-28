"""S043d — from home to the first train, and back, through the journey planner port."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from typing import Any

from escale_core.connections import (
    Journey,
    PlannerOff,
    PlannerUnreachable,
    Query,
    Ride,
    Stop,
)
from escale_core.home_place import HomePlace
from escale_core.importer import reservation_from_jsonld
from escale_core.transfers import home_ends, transfer

HOME = HomePlace("10 Rue de Rivoli, Paris", 48.8556, 2.3602)
LYON = {
    "@type": "TrainStation",
    "name": "Paris Gare de Lyon",
    "geo": {"@type": "GeoCoordinates", "latitude": 48.8443, "longitude": 2.3744},
}
MARSEILLE = {
    "@type": "TrainStation",
    "name": "Marseille Saint-Charles",
    "geo": {"@type": "GeoCoordinates", "latitude": 43.3027, "longitude": 5.3806},
}


def train(number: str, leaves: str, arrives: str, origin: Any, destination: Any) -> Any:
    r = reservation_from_jsonld(
        {
            "@type": "TrainReservation",
            "reservationNumber": number,
            "reservationFor": {
                "@type": "TrainTrip",
                "trainNumber": number,
                "departureStation": origin,
                "arrivalStation": destination,
                "departureTime": leaves,
                "arrivalTime": arrives,
            },
        },
        (),
    )
    assert r is not None
    return r


OUT = train("6107", "2027-01-15T10:12:00+01:00", "2027-01-15T13:30:00+01:00", LYON, MARSEILLE)
BACK = train("6190", "2027-01-17T16:20:00+01:00", "2027-01-17T19:40:00+01:00", MARSEILLE, LYON)


def at(text: str) -> datetime:
    return datetime.fromisoformat(text)


def walk_metro(leave: str, arrive: str) -> Journey:
    middle = at(leave) + (at(arrive) - at(leave)) / 2
    return Journey(
        (
            Ride("walk", "", Stop("START", at(leave)), Stop("Saint-Paul", middle)),
            Ride(
                "local",
                "1",
                Stop("Saint-Paul", middle),
                Stop("Gare de Lyon", at(arrive)),
                kind="metro",
            ),
        )
    )


class Planner:
    def __init__(self, journeys: list[Journey], error: Exception | None = None) -> None:
        self.journeys, self.error = journeys, error
        self.queries: list[Query] = []

    async def plan(self, query: Query) -> list[Journey]:
        self.queries.append(query)
        if self.error is not None:
            raise self.error
        return self.journeys


def test_the_ends_are_the_first_departure_and_the_last_arrival() -> None:
    [first, last] = home_ends([BACK, OUT])
    assert (first.kind, first.reservation, first.station.name) == (
        "from_home",
        OUT,
        "Paris Gare de Lyon",
    )
    assert first.at == at("2027-01-15T10:02:00+01:00")  # 10 minutes before the train
    assert (last.kind, last.reservation, last.at) == ("home", BACK, at("2027-01-17T19:40:00+01:00"))


def test_from_home_arrives_in_time_and_leaves_as_late_as_it_can() -> None:
    [first, _] = home_ends([OUT, BACK])
    planner = Planner(
        [
            walk_metro("2027-01-15T09:37:00+01:00", "2027-01-15T09:47:00+01:00"),
            walk_metro("2027-01-15T09:42:00+01:00", "2027-01-15T09:52:00+01:00"),
            walk_metro("2027-01-15T09:55:00+01:00", "2027-01-15T10:05:00+01:00"),  # too late
        ]
    )
    found = asyncio.run(transfer(first, HOME, planner))
    assert found.journey is not None and found.journey.departure == at("2027-01-15T09:42:00+01:00")
    [query] = planner.queries
    assert query.arrive_by and query.modes == frozenset({"local"})
    assert query.origin.point == (HOME.lat, HOME.lon) and query.destination.point == (
        48.8443,
        2.3744,
    )
    assert query.after == at("2027-01-15T10:02:00+01:00")


def test_home_leaves_after_the_arrival() -> None:
    [_, last] = home_ends([OUT, BACK])
    planner = Planner(
        [
            walk_metro("2027-01-17T19:35:00+01:00", "2027-01-17T19:45:00+01:00"),  # before it
            walk_metro("2027-01-17T19:48:00+01:00", "2027-01-17T19:58:00+01:00"),
        ]
    )
    found = asyncio.run(transfer(last, HOME, planner))
    assert found.journey is not None and found.journey.departure == at("2027-01-17T19:48:00+01:00")
    [query] = planner.queries
    assert not query.arrive_by and query.origin.name == "Paris Gare de Lyon"


def test_why_there_is_no_way() -> None:
    [first, _] = home_ends([OUT, BACK])
    assert asyncio.run(transfer(first, HOME, Planner([], PlannerOff()))).reason == "off"
    assert asyncio.run(transfer(first, HOME, Planner([], PlannerUnreachable()))).reason == "offline"
    nothing = asyncio.run(transfer(first, HOME, Planner([])))
    assert nothing.journey is None and nothing.reason is None


def test_a_single_train_has_both_ends_and_a_station_without_its_point_none() -> None:
    assert [e.kind for e in home_ends([OUT])] == ["from_home", "home"]
    blind = train(
        "1",
        "2027-01-15T10:12:00+01:00",
        "2027-01-15T11:00:00+01:00",
        {"@type": "TrainStation", "name": "Nowhere"},
        MARSEILLE,
    )
    assert [e.kind for e in home_ends([blind])] == ["home"]
    assert home_ends([]) == []


def test_the_duration_is_the_journey_s() -> None:
    j = walk_metro("2027-01-15T09:42:00+01:00", "2027-01-15T09:52:00+01:00")
    assert j.duration == timedelta(minutes=10)


def test_a_first_station_without_its_point_gives_no_way_from_home() -> None:
    blind = train(
        "1",
        "2027-01-15T08:00:00+01:00",
        "2027-01-15T09:00:00+01:00",
        {"@type": "TrainStation", "name": "Nowhere"},
        LYON,
    )
    assert [e.kind for e in home_ends([blind, OUT, BACK])] == ["home"]


ANSWER = {
    "itineraries": [
        {
            "legs": [
                {
                    "mode": "WALK",
                    "from": {"name": "START"},
                    "to": {"name": "Saint-Paul (Le Marais)"},
                    "startTime": "2027-01-15T08:37:00Z",
                    "endTime": "2027-01-15T08:41:00Z",
                },
                {
                    "mode": "SUBWAY",
                    "routeShortName": "1",
                    "from": {"name": "Saint-Paul (Le Marais)"},
                    "to": {"name": "Gare de Lyon"},
                    "startTime": "2027-01-15T08:41:00Z",
                    "endTime": "2027-01-15T08:45:00Z",
                },
                {
                    "mode": "WALK",
                    "from": {"name": "Gare de Lyon"},
                    "to": {"name": "END"},
                    "startTime": "2027-01-15T08:45:00Z",
                    "endTime": "2027-01-15T08:47:00Z",
                },
            ]
        }
    ],
    "direct": [
        {
            "legs": [
                {
                    "mode": "WALK",
                    "from": {"name": "START"},
                    "to": {"name": "END"},
                    "startTime": "2027-01-15T08:30:00Z",
                    "endTime": "2027-01-15T08:56:00Z",
                }
            ]
        }
    ],
}


def test_transitous_answers_the_town_s_transport_with_its_walks() -> None:
    from collections.abc import Mapping
    from datetime import UTC

    from escale_core.adapters.transitous_planner import TransitousPlanner
    from escale_core.connections import Place

    urls: list[str] = []

    def fetch(url: str, headers: Mapping[str, str]) -> object:
        urls.append(url)
        return ANSWER

    query = Query(
        Place("Home", (48.8556, 2.3602)),
        Place("Paris Gare de Lyon", (48.8443, 2.3744)),
        datetime(2027, 1, 15, 9, 2, tzinfo=UTC),
        frozenset({"local"}),
        arrive_by=True,
    )
    metro, walk = asyncio.run(TransitousPlanner(fetch).plan(query))
    rides = [(r.mode, r.kind, r.name) for r in metro.rides]
    assert rides == [("walk", "", ""), ("local", "metro", "1"), ("walk", "", "")]
    assert metro.duration == timedelta(minutes=10)
    assert [r.mode for r in walk.rides] == ["walk"] and walk.duration == timedelta(minutes=26)
    [url] = urls
    assert "arriveBy=true" in url and "transitModes=TRANSIT" in url
    assert "time=2027-01-15T09%3A02%3A00Z" in url


def test_an_end_far_from_home_has_no_way_from_or_to_it() -> None:
    """A one-way trip from Paris ends in Marseille: no way home from there."""
    assert [e.kind for e in home_ends([OUT], HOME)] == ["from_home"]
    assert [e.kind for e in home_ends([OUT, BACK], HOME)] == ["from_home", "home"]
    lyon_home = HomePlace("Place Bellecour, Lyon", 45.7578, 4.8320)
    assert home_ends([OUT, BACK], lyon_home) == []
