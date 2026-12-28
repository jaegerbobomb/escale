"""S043d — "From home" and "Home" cards at a trip's ends, through the planner port."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from escale_core.connections import Gated, Journey, Query, Ride, Stop
from escale_core.extraction import Document
from escale_core.home_place import HomePlace
from escale_core.importer import reservation_from_jsonld
from escale_core.settings import NetworkSources, SettingsFile
from escale_core.sources import TRANSIT_LIVE
from escale_core.store import InMemoryReservationStore
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, click, tagged, texts, walk

scenarios("S043d.feature")

HOME = HomePlace("10 Rue de Rivoli, Paris", 48.8556, 2.3602)
LYON = {
    "@type": "TrainStation",
    "name": "Paris Gare de Lyon",
    "geo": {"@type": "GeoCoordinates", "latitude": 48.8443, "longitude": 2.3744},
}
MAR = MARSEILLE = {
    "@type": "TrainStation",
    "name": "Marseille Saint-Charles",
    "geo": {"@type": "GeoCoordinates", "latitude": 43.3027, "longitude": 5.3806},
}


def train(number: str, leaves: str, arrives: str, origin: Any, destination: Any) -> dict[str, Any]:
    return {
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


def way(leave: datetime, minutes: int) -> Journey:
    walk_end = leave + timedelta(minutes=4)
    arrive = leave + timedelta(minutes=minutes)
    return Journey(
        (
            Ride("walk", "", Stop("START", leave), Stop("Saint-Paul", walk_end)),
            Ride("local", "1", Stop("Saint-Paul", walk_end), Stop("Lyon", arrive), kind="metro"),
        )
    )


class Planner:
    def __init__(self) -> None:
        self.queries: list[Query] = []

    async def plan(self, query: Query) -> list[Journey]:
        self.queries.append(query)
        if query.arrive_by:
            return [way(query.after - timedelta(minutes=20), 10)]
        return [way(query.after + timedelta(minutes=8), 10)]


class World:
    def __init__(self, tmp: Path, elements: list[dict[str, Any]], live: bool, home: bool = True):
        self.settings = SettingsFile(tmp / "settings.json")
        if home:
            self.settings.save_home_place(HOME)
        sources = NetworkSources(self.settings)
        sources.set(TRANSIT_LIVE, live)
        self.planner = Planner()
        store = InMemoryReservationStore()
        found = [r for r in (reservation_from_jsonld(e, ("d",)) for e in elements) if r]
        asyncio.run(store.add(Document("d", "t.pdf", "application/pdf"), found))
        first = datetime.fromisoformat(elements[0]["reservationFor"]["departureTime"])
        self.launched: list[str] = []
        self.shell = Shell(
            store=store,
            clock=lambda: first - timedelta(days=1),
            options=self.settings,
            sources=sources,
            planner=Gated(self.planner, lambda: sources.enabled(TRANSIT_LIVE)),
        )
        self.shell.launch = self._launch
        self.page = FakePage(width=1000)
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())
        asyncio.run(self.shell.load_transfers())

    async def _launch(self, url: str) -> None:
        self.launched.append(url)

    def card(self, kind: str) -> Any:
        return tagged(self.shell.body, "transfer", kind)


@pytest.fixture
def world(tmp_path: Path) -> dict[str, Any]:
    return {"tmp": tmp_path, "live": True, "elements": []}


@given(parsers.parse("a home place and a train at {time} from Paris Gare de Lyon"))
def a_train(world: dict[str, Any], time: str) -> None:
    world["elements"] = [
        train("6107", f"2027-01-15T{time}:00+01:00", "2027-01-15T13:30:00+01:00", LYON, MARSEILLE)
    ]


@given(parsers.parse("a home place and a last train arriving at {time} at Paris Gare de Lyon"))
def a_last_train(world: dict[str, Any], time: str) -> None:
    world["elements"] = [
        train("6107", "2027-01-15T10:12:00+01:00", "2027-01-15T13:30:00+01:00", LYON, MARSEILLE),
        train("6190", "2027-01-17T16:20:00+01:00", f"2027-01-17T{time}:00+01:00", MARSEILLE, LYON),
    ]


@given('a home place and "Live trains from Transitous" off')
def source_off(world: dict[str, Any]) -> None:
    world["live"] = False
    a_train(world, "10:12")


@when('the trip is shown with "Live trains from Transitous" on')
def shown_on(world: dict[str, Any]) -> None:
    world["w"] = World(world["tmp"], world["elements"], live=True)


@when("the trip is shown")
def shown(world: dict[str, Any]) -> None:
    world["w"] = World(world["tmp"], world["elements"], live=world["live"])


FROM_HOME = (
    'a "From home" card before the train says when to leave, early enough to be at the station '
    "by {time}"
)


@then(parsers.parse(FROM_HOME))
def from_home(world: dict[str, Any], time: str) -> None:
    w: World = world["w"]
    card = texts(w.card("from_home"))
    assert "From home" in card
    assert any(t.startswith("Leave at 09:42") for t in card)  # arrives 09:52, before 10:02
    [query] = [q for q in w.planner.queries if q.arrive_by]
    assert f"{query.after:%H:%M}" == time
    blocks = list(walk(w.shell.body))
    first_train = next(c for c in blocks if isinstance(c.data, dict) and "segment" in c.data)
    assert blocks.index(w.card("from_home")) < blocks.index(first_train)


@then('a "Home" card after the train says how long the way home takes')
def back_home(world: dict[str, Any]) -> None:
    w: World = world["w"]
    card = texts(w.card("home"))
    assert "Home" in card and any("10 min" in t for t in card)


@then('the "From home" card offers "Get There" only, and nothing is asked')
def off(world: dict[str, Any]) -> None:
    w: World = world["w"]
    card = w.card("from_home")
    assert w.planner.queries == []
    assert not any(t.startswith("Leave at") for t in texts(card))
    click(tagged(card, "get_there", "from_home"))
    assert w.launched and "48.8443" in w.launched[0]


def test_no_card_without_a_home_place(tmp_path: Path) -> None:
    elements = [
        train("1", "2027-01-15T10:12:00+01:00", "2027-01-15T13:30:00+01:00", LYON, MARSEILLE)
    ]
    w = World(tmp_path, elements, live=True, home=False)
    assert [
        c for c in walk(w.shell.body) if isinstance(c.data, dict) and "transfer" in c.data
    ] == []
    assert w.planner.queries == []


def test_the_lines_are_said_in_the_user_s_words(tmp_path: Path) -> None:
    elements = [
        train("1", "2027-01-15T10:12:00+01:00", "2027-01-15T13:30:00+01:00", LYON, MARSEILLE)
    ]
    w = World(tmp_path, elements, live=True)
    assert "Metro 1" in " ".join(texts(w.card("from_home")))
