"""S086 — the next departures from a train's station, behind a port."""

from __future__ import annotations

import asyncio
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

import pytest

from escale_core.adapters.transitous_board import TransitousBoard
from escale_core.connections import (
    Journey,
    Limited,
    PlannerBusy,
    PlannerUnreachable,
    Query,
)
from escale_core.departures import (
    Board,
    BoardQuery,
    Departure,
    GuardedBoard,
    board,
    board_query,
    guarded_pair,
)
from escale_core.importer import reservation_from_jsonld

DATA = Path(__file__).parent / "data" / "transitous"
LEAVES = datetime.fromisoformat("2026-12-02T11:52:00+01:00")
UTC = datetime.fromisoformat


def tgv(**trip: Any) -> Any:
    r = reservation_from_jsonld(
        {
            "@type": "TrainReservation",
            "reservationFor": {
                "@type": "TrainTrip",
                "trainNumber": "TGV INOUI 6613",
                "departureStation": {
                    "@type": "TrainStation",
                    "name": "Paris Gare de Lyon",
                    "geo": {"@type": "GeoCoordinates", "latitude": 48.8449, "longitude": 2.3735},
                },
                "arrivalStation": {"@type": "TrainStation", "name": "Lyon Part-Dieu"},
                "departureTime": LEAVES.isoformat(),
                **trip,
            },
        },
        (),
    )
    assert r is not None
    return r


class Server:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, list[str]]]] = []

    def __call__(self, url: str, headers: dict[str, str]) -> Any:
        parsed = urlparse(url)
        self.calls.append((parsed.path, parse_qs(parsed.query)))
        assert headers["User-Agent"].startswith("Escale/")
        name = {
            "reverse-geocode": "reverse-paris-gare-de-lyon.json",
            "stoptimes": "stoptimes-paris-gare-de-lyon.json",
        }[parsed.path.rsplit("/", 1)[-1]]
        return json.loads((DATA / name).read_text())


def test_the_board_from_transitous() -> None:
    server = Server()
    query = board_query(tgv(), LEAVES - timedelta(days=1))
    assert query is not None
    found = asyncio.run(TransitousBoard(server).departures(query))
    assert len(found) == 9
    assert found[4] == Departure(
        "TGV INOUI 6613",
        None,
        UTC("2026-12-02T10:52:00+00:00"),
        UTC("2026-12-02T10:52:00+00:00"),
        "13",
    )
    assert found[0].line == "A" and found[0].direction == "QIWI" and found[0].platform is None
    stoptimes = server.calls[-1][1]
    assert stoptimes["time"] == ["2026-12-02T10:52:00Z"] and stoptimes["mode"] == ["RAIL"]
    assert stoptimes["n"] == ["12"]


def test_from_now_once_the_booked_time_is_past() -> None:
    now = LEAVES + timedelta(minutes=30, seconds=17)
    query = board_query(tgv(), now)
    assert query is not None and query.after == now.replace(second=0)


def test_a_flight_or_a_station_without_a_name_has_no_board() -> None:
    assert board_query(tgv(departureStation={"@type": "TrainStation"}), LEAVES) is None


class Fixed:
    def __init__(self, found: list[Departure] | Exception) -> None:
        self.found, self.asked = found, 0

    async def departures(self, query: BoardQuery) -> list[Departure]:
        self.asked += 1
        if isinstance(self.found, Exception):
            raise self.found
        return list(self.found)


def late(minutes: int) -> Departure:
    at = LEAVES + timedelta(minutes=minutes)
    return Departure("TER", "Dijon", at, at, None)


def guard(inner: Fixed, on: bool = True, clock: Any = None) -> GuardedBoard:
    clock = clock or (lambda: LEAVES)
    return GuardedBoard(inner, lambda: on, clock, Limited(None, clock))  # type: ignore[arg-type]


def test_departures_before_the_question_are_left_out_unless_late() -> None:
    early = Departure("RER A", None, LEAVES - timedelta(minutes=2), None, None)
    still = Departure(
        "TER", None, LEAVES - timedelta(minutes=2), LEAVES + timedelta(minutes=5), None
    )
    found = asyncio.run(board(tgv(), guard(Fixed([early, still])), LEAVES - timedelta(hours=1)))
    assert found.departures == (still,)


def test_the_use_case_sorts_and_says_why_none() -> None:
    found = asyncio.run(board(tgv(), guard(Fixed([late(9), late(3)])), LEAVES))
    assert [d.scheduled.minute for d in found.departures] == [55, 1]
    assert asyncio.run(board(tgv(), guard(Fixed([])), LEAVES)) == Board()
    assert asyncio.run(board(tgv(), guard(Fixed([]), on=False), LEAVES)).reason == "off"
    offline = guard(Fixed(PlannerUnreachable()))
    assert asyncio.run(board(tgv(), offline, LEAVES)).reason == "offline"


def test_nothing_is_asked_while_off() -> None:
    inner = Fixed([late(3)])
    asyncio.run(board(tgv(), guard(inner, on=False), LEAVES))
    assert inner.asked == 0


def test_the_same_question_is_answered_from_the_cache() -> None:
    now = [LEAVES]
    inner = Fixed([late(3)])
    guarded = guard(inner, clock=lambda: now[0])
    for _ in range(3):
        asyncio.run(board(tgv(), guarded, LEAVES))
    assert inner.asked == 1
    now[0] += timedelta(minutes=3)
    asyncio.run(board(tgv(), guarded, LEAVES))
    assert inner.asked == 2


class Planner:
    async def plan(self, query: Query) -> list[Journey]:
        return []


def test_the_board_and_the_planner_share_one_budget() -> None:
    planner, departures = guarded_pair(Planner(), Fixed([]), lambda: True, lambda: LEAVES)
    first = board_query(tgv(), LEAVES)
    assert first is not None
    for minute in range(6):  # six different questions: each one asks
        later = LEAVES + timedelta(minutes=minute)
        asyncio.run(departures.departures(BoardQuery(first.station, later, first.modes)))
    with pytest.raises(PlannerBusy):
        asyncio.run(planner.plan(Query(first.station, first.station, LEAVES, first.modes)))
