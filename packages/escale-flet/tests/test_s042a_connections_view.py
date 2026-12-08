"""S042a — "Find another connection…" lists the other trains, behind the planner port.

The provider is a fake ``JourneyPlanner``, composed as the app composes Transitous
(``connections.guarded``): what the sheet shows does not depend on who answers.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenario, then, when

from escale_core.connections import Journey, PlannerUnreachable, Query, Ride, Stop, guarded
from escale_core.importer import reservation_from_jsonld
from escale_core.settings import NetworkSources, SettingsFile
from escale_core.sources import TRANSIT_LIVE
from escale_core.store import InMemoryReservationStore
from escale_flet.connections_view import SAID, TITLE
from escale_flet.shell import WELCOMED, Shell
from escale_flet.testing import FakePage, button, click, tagged, texts, walk

BOOKED = datetime.fromisoformat("2026-12-09T08:00:00+01:00")
NOW = BOOKED - timedelta(minutes=30)
FIND = "Find another connection…"


def journey(leaves: str, minutes: int = 121, name: str = "TGV INOUI 6609", **kw: Any) -> Journey:
    at = datetime.fromisoformat(leaves)
    return Journey(
        (
            Ride(
                "train",
                name,
                Stop("Paris Gare de Lyon", at),
                Stop("Lyon Part-Dieu", at + timedelta(minutes=minutes)),
                **kw,
            ),
        )
    )


NEXT = [
    journey("2026-12-09T09:30:00+01:00", name="TGV INOUI 6611"),
    journey("2026-12-09T08:46:00+01:00", minutes=118, name="OUIGO 7805"),
    journey("2026-12-09T09:00:00+01:00", cancelled=True),
]


class Planner:
    """The provider: the journeys it knows, and every question it was asked."""

    def __init__(self, journeys: list[Journey] | Exception) -> None:
        self.journeys = journeys
        self.asked: list[Query] = []

    async def plan(self, query: Query) -> list[Journey]:
        self.asked.append(query)
        if isinstance(self.journeys, Exception):
            raise self.journeys
        return list(self.journeys)


def train(cancelled: bool = True) -> dict[str, Any]:
    raw: dict[str, Any] = {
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
        },
    }
    if cancelled:
        raw["reservationStatus"] = "http://schema.org/ReservationCancelled"
    return raw


class World:
    def __init__(self, folder: Path) -> None:
        self.settings = SettingsFile(folder / "settings.json")
        self.settings.save_option(WELCOMED, True)
        self.sources = NetworkSources(self.settings)
        self.sources.set(TRANSIT_LIVE, True)
        self.planner = Planner(NEXT)
        self.page = FakePage(width=1000)
        self.store = InMemoryReservationStore()

    def keep(self, raw: dict[str, Any]) -> None:
        r = reservation_from_jsonld(raw, ())
        assert r is not None
        asyncio.run(self.store.add(None, [r]))

    def start(self) -> None:
        self.shell = Shell(
            store=self.store,
            clock=lambda: NOW,
            sources=self.sources,
            options=self.settings,
            planner=guarded(self.planner, lambda: self.sources.enabled(TRANSIT_LIVE), lambda: NOW),
        )
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())

    def sheet(self) -> ft.BottomSheet:
        assert isinstance(self.page.dialog, ft.BottomSheet)
        assert TITLE in texts(self.page.dialog)
        return self.page.dialog

    def rows(self) -> list[Journey]:
        return [
            c.data["journey"]
            for c in walk(self.sheet())
            if isinstance(c.data, dict) and "journey" in c.data
        ]


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


@scenario("S042a.feature", "Alternatives to a cancelled train")
def test_alternatives_to_a_cancelled_train() -> None:
    pass


@scenario("S042a.feature", "Live trains off")
def test_live_trains_off() -> None:
    pass


@given("a cancelled train from Paris Gare de Lyon to Lyon Part-Dieu")
def a_cancelled_train(world: World) -> None:
    world.keep(train())
    world.start()


@given('the "Live trains from Transitous" source is off')
def live_off(world: World) -> None:
    world.keep(train())
    world.sources.set(TRANSIT_LIVE, False)
    world.start()


@when('the user chooses "Find another connection…"')
def find(world: World) -> None:
    click(button(world.shell.body, FIND))


@then("the sheet lists the next trains to Lyon Part-Dieu, with their times")
def listed(world: World) -> None:
    [query] = world.planner.asked
    assert query.destination.name == "Lyon Part-Dieu"
    assert query.after == BOOKED  # the booked time is later than now
    assert [j.rides[0].name for j in world.rows()] == ["OUIGO 7805", "TGV INOUI 6611"]
    shown = texts(world.sheet())
    assert "08:46 → 10:44" in shown and "09:30 → 11:31" in shown
    assert "OUIGO 7805 · Direct" in shown and "1 h 58" in shown
    assert "Paris Gare de Lyon → Lyon Part-Dieu" in shown


@then("the sheet says that live trains are off in Preferences, and nothing is asked")
def said_off(world: World) -> None:
    assert world.planner.asked == []
    assert SAID["off"] in texts(world.sheet())
    assert world.rows() == []


# --- around the scenarios ---


def test_the_booking_menu_finds_another_connection_too(world: World) -> None:
    world.keep(train(cancelled=False))
    world.start()
    assert world.shell.trip is not None
    world.shell.open_detail(world.shell.trip.reservations[0])
    assert world.page.appbar is not None
    menu = tagged(world.page.appbar.actions, "booking_menu")
    item = next(i for i in menu.items if "Find Another Connection…" in texts(i.content))
    click(item)
    assert [j.rides[0].name for j in world.rows()] == ["OUIGO 7805", "TGV INOUI 6611"]


def test_no_planner_no_action(world: World) -> None:
    world.keep(train())
    world.shell = Shell(store=world.store, clock=lambda: NOW)
    world.shell.mount(cast(ft.Page, world.page))
    asyncio.run(world.shell.refresh())
    with pytest.raises(LookupError):
        button(world.shell.body, FIND)


def test_no_answer_is_said(world: World) -> None:
    world.planner = Planner(PlannerUnreachable())
    world.keep(train())
    world.start()
    click(button(world.shell.body, FIND))
    assert SAID["offline"] in texts(world.sheet())


def test_none_found_is_said(world: World) -> None:
    world.planner = Planner([])
    world.keep(train())
    world.start()
    click(button(world.shell.body, FIND))
    assert "No other connection found from 08:00." in texts(world.sheet())


def test_a_flight_has_no_such_action(world: World) -> None:
    world.keep(
        {
            "@type": "FlightReservation",
            "reservationNumber": "XYZ",
            "reservationStatus": "http://schema.org/ReservationCancelled",
            "reservationFor": {
                "@type": "Flight",
                "flightNumber": "123",
                "airline": {"@type": "Airline", "iataCode": "AF"},
                "departureAirport": {"@type": "Airport", "iataCode": "CDG"},
                "arrivalAirport": {"@type": "Airport", "iataCode": "LYS"},
                "departureTime": BOOKED.isoformat(),
                "arrivalTime": (BOOKED + timedelta(hours=1)).isoformat(),
            },
        }
    )
    world.start()
    with pytest.raises(LookupError):
        button(world.shell.body, FIND)
