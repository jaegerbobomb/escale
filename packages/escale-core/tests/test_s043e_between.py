"""S043e — the way between two places of a trip, through the planner port."""

from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any

from escale_core.connections import Journey, Query
from escale_core.importer import reservation_from_jsonld
from escale_core.transfers import between_ends, transfer


def geo(lat: float, lon: float) -> dict[str, Any]:
    return {"@type": "GeoCoordinates", "latitude": lat, "longitude": lon}


NORD = {"@type": "TrainStation", "name": "Paris Gare du Nord", "geo": geo(48.8809, 2.3553)}
PANCRAS = {"@type": "TrainStation", "name": "London St Pancras", "geo": geo(51.5319, -0.1263)}
HOXTON = {"@type": "LodgingBusiness", "name": "The Hoxton, Holborn", "geo": geo(51.5174, -0.1137)}
TATE = {"@type": "Place", "name": "Tate Modern", "geo": geo(51.5076, -0.0994)}
NEXT_DOOR = {"@type": "Place", "name": "Next door", "geo": geo(51.5175, -0.1138)}


def booking(element: dict[str, Any]) -> Any:
    r = reservation_from_jsonld(element, ())
    assert r is not None
    return r


def train(number: str, leaves: str, arrives: str, origin: Any, destination: Any) -> Any:
    return booking(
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
        }
    )


OUT = train("9014", "2026-07-08T08:01:00+02:00", "2026-07-08T09:30:00+01:00", NORD, PANCRAS)
BACK = train("9039", "2026-07-10T17:04:00+01:00", "2026-07-10T20:20:00+02:00", PANCRAS, NORD)
STAY = booking(
    {
        "@type": "LodgingReservation",
        "reservationNumber": "H1",
        "reservationFor": HOXTON,
        "checkinTime": "2026-07-08T15:00:00+01:00",
        "checkoutTime": "2026-07-10T11:00:00+01:00",
    }
)


def event(name: str, place: Any, start: str) -> Any:
    return booking(
        {
            "@type": "EventReservation",
            "reservationNumber": name,
            "reservationFor": {
                "@type": "Event",
                "name": name,
                "location": place,
                "startDate": start,
            },
        }
    )


TATE_VISIT = event("Tate", TATE, "2026-07-09T11:00:00+01:00")


def at(text: str) -> datetime:
    return datetime.fromisoformat(text)


def test_from_the_station_to_the_hotel_leaves_after_the_arrival() -> None:
    [first, *_] = between_ends([OUT, STAY, BACK])
    assert first.origin is not None and first.origin.name == "London St Pancras"
    assert first.station.name == "The Hoxton, Holborn"
    assert (first.reservation, first.part, first.arrive_by) == (STAY, None, False)
    assert first.at == at("2026-07-08T09:30:00+01:00")


def test_from_the_hotel_to_the_next_train_arrives_ten_minutes_ahead() -> None:
    [_, last] = between_ends([OUT, STAY, BACK])
    assert last.origin is not None and last.origin.name == "The Hoxton, Holborn"
    assert (last.station.name, last.reservation, last.arrive_by) == (
        "London St Pancras",
        BACK,
        True,
    )
    assert last.at == at("2026-07-10T16:54:00+01:00")


def test_to_an_event_it_arrives_by_its_start_and_never_back_to_the_check_out() -> None:
    ends = between_ends([OUT, STAY, TATE_VISIT, BACK])
    assert [(e.origin.name if e.origin else "", e.station.name) for e in ends] == [
        ("London St Pancras", "The Hoxton, Holborn"),
        ("The Hoxton, Holborn", "Tate Modern"),
        ("The Hoxton, Holborn", "London St Pancras"),
    ]
    tate = ends[1]
    assert tate.arrive_by and tate.at == at("2026-07-09T11:00:00+01:00")


def test_places_next_door_or_without_a_point_have_no_way() -> None:
    neighbour = event("Bar", NEXT_DOOR, "2026-07-09T20:00:00+01:00")
    nowhere = {"@type": "Place", "name": "Somewhere"}
    blind = event("Somewhere", nowhere, "2026-07-08T12:00:00+01:00")  # between them
    ends = between_ends([STAY, neighbour])
    assert ends == []
    assert [e.station.name for e in between_ends([OUT, blind, STAY])] == []


class Planner:
    def __init__(self) -> None:
        self.queries: list[Query] = []

    async def plan(self, query: Query) -> list[Journey]:
        self.queries.append(query)
        return []


def test_the_way_is_asked_between_the_two_places() -> None:
    [first, *_] = between_ends([OUT, STAY, BACK])
    planner = Planner()
    found = asyncio.run(transfer(first, None, planner))
    [query] = planner.queries
    assert (query.origin.name, query.destination.name) == (
        "London St Pancras",
        "The Hoxton, Holborn",
    )
    assert not query.arrive_by and query.modes == frozenset({"local"})
    assert found.journey is None and found.reason is None
