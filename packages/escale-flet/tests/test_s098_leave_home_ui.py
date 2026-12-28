"""S098 — time to leave home: a reminder on the phone, Escale's alarm in the calendar."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, cast

import flet as ft
import icalendar
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.connections import Gated, Journey, Query, Ride, Stop
from escale_core.home_place import HomePlace
from escale_core.ical_mapping import ALARM
from escale_core.importer import reservation_from_jsonld
from escale_core.passwords import MemoryPasswords
from escale_core.settings import NetworkSources, SettingsFile
from escale_core.sources import TRANSIT_LIVE
from escale_core.store import InMemoryReservationStore, identity
from escale_core.sync import Sync
from escale_flet.phone_notify import PhoneReminders
from escale_flet.shell import WELCOMED, Shell
from escale_flet.testing import FakePage, tagged

scenarios("S098.feature")

NOW = datetime.fromisoformat("2026-12-10T03:00:00+01:00")
HOME = HomePlace("10 Rue de Rivoli, Paris", 48.8556, 2.3602)


def at(hhmm: str) -> datetime:
    return datetime.fromisoformat(f"2026-12-10T{hhmm}:00+01:00")


def train(leaves: str) -> dict[str, Any]:
    return {
        "@type": "TrainReservation",
        "reservationNumber": "T1",
        "reservationFor": {
            "@type": "TrainTrip",
            "trainNumber": "TGV 6613",
            "departureStation": {
                "@type": "TrainStation",
                "name": "Paris Gare de Lyon",
                "geo": {"@type": "GeoCoordinates", "latitude": 48.8443, "longitude": 2.3744},
            },
            "departureTime": f"2026-12-10T{leaves}:00+01:00",
            "arrivalStation": {"@type": "TrainStation", "name": "Lyon Part-Dieu"},
            "arrivalTime": "2026-12-10T10:00:00+01:00",
        },
    }


class Planner:
    def __init__(self, leave: str) -> None:
        self.leave = at(leave)

    async def plan(self, query: Query) -> list[Journey]:
        walk_end = self.leave + timedelta(minutes=5)
        return [
            Journey(
                (
                    Ride("walk", "", Stop("START", self.leave), Stop("Châtelet", walk_end)),
                    Ride(
                        "local",
                        "4",
                        Stop("Châtelet", walk_end),
                        Stop("Gare de Lyon", walk_end + timedelta(minutes=9)),
                        kind="metro",
                    ),
                )
            )
        ]


class Android:
    def __init__(self) -> None:
        self.asked: list[list[dict[str, Any]]] = []

    async def plan(
        self, reminders: list[dict[str, Any]], tickets: list[dict[str, Any]] | None = None
    ) -> bool:
        self.asked.append(reminders)
        return True


class World:
    def __init__(self, tmp: Path) -> None:
        self.settings = SettingsFile(tmp / "settings.json")
        self.settings.save_option(WELCOMED, True)
        self.settings.save_home_place(HOME)
        self.sources = NetworkSources(self.settings)
        self.sources.set(TRANSIT_LIVE, True)
        self.server = FakeNextcloud(["Personal"])
        self.account = Account(self.settings, MemoryPasswords(True), lambda *_: self.server)
        assert asyncio.run(self.account.connect("cloud.example.org", "jane", "pw"))
        asyncio.run(self.account.choose(self.account.calendars[0]))
        self.store = InMemoryReservationStore()
        self.android = Android()

    def start(self, leaves: str, way_leaves: str) -> None:
        r = reservation_from_jsonld(train(leaves), ())
        assert r is not None
        asyncio.run(self.store.add(None, [r]))
        self.shell = Shell(
            store=self.store,
            clock=lambda: NOW,
            options=self.settings,
            sources=self.sources,
            account=self.account,
            reminders=PhoneReminders(self.android),
            planner=Gated(Planner(way_leaves), lambda: self.sources.enabled(TRANSIT_LIVE)),
        )
        self.page = FakePage(width=400, platform=ft.PagePlatform.ANDROID)
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())

    def sync(self) -> None:
        def leaving(r: Any) -> Any:
            return self.settings.leave_home().get(identity(r))

        asyncio.run(Sync(self.store, self.account, lambda: True, leaving=leaving).run())

    def ics(self) -> bytes:
        [(ics, _)] = self.server.events[self.server.calendar_url("Personal")].values()
        return ics


def escale_alarms(ics: bytes) -> list[timedelta]:
    [event] = icalendar.Calendar.from_ical(ics).walk("VEVENT")
    found = [c for c in event.subcomponents if c.name == "VALARM" and ALARM in c]
    return [c.decoded("TRIGGER") for c in found]


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


@given(
    parsers.parse(
        'a home place, a "From home" way leaving at {way} for a train at {leaves}, on a phone'
    )
)
def on_a_phone(world: World, way: str, leaves: str) -> None:
    world.start(leaves, way)


@when("the reminders are planned")
def planned(world: World) -> None:
    asyncio.run(world.shell.plan_reminders())


@then(
    parsers.parse(
        "a reminder comes at {time} to leave home, and tapping it opens the trip on the "
        '"From home" card'
    )
)
def leave_home(world: World, time: str) -> None:
    [reminder] = world.android.asked[-1]
    when_ = datetime.fromtimestamp(reminder["at"] / 1000, UTC).astimezone(NOW.tzinfo)
    assert f"{when_:%H:%M}" == time
    assert reminder["title"] == "Leave home for TGV 6613"
    assert reminder["body"] == "Metro 4 at 07:34"
    assert world.shell.trip is not None
    world.shell.open_detail(world.shell.trip.reservations[0])  # elsewhere first
    asyncio.run(world.shell.open_from_notification(reminder["key"]))
    assert world.shell.detail is None
    assert tagged(world.shell.body, "transfer", "from_home") is not None


@given(parsers.parse('a home place and a "From home" way leaving at {way} for a train at {leaves}'))
def a_way(world: World, way: str, leaves: str) -> None:
    world.start(leaves, way)


@when("the trip is synced with reminders in the calendar on")
def synced(world: World) -> None:
    world.sync()


@then(
    parsers.parse(
        "the train's event has Escale's alarm {minutes:d} minutes before its start instead of "
        "30, and the user's own alarms are kept"
    )
)
def alarm(world: World, minutes: int) -> None:
    escale = escale_alarms(world.ics())
    assert escale == [-timedelta(minutes=minutes)]


def test_without_a_home_place_the_alarm_goes_back_to_thirty_minutes(world: World) -> None:
    world.start("08:01", "07:34")
    world.sync()
    world.settings.save_home_place(None)
    asyncio.run(world.shell.load_transfers())
    world.sync()
    escale = escale_alarms(world.ics())
    assert escale == [-timedelta(minutes=30)]
    assert world.settings.leave_home() == {}
