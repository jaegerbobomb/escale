"""S041d — the reminders a phone is handed, to show before each departure with Escale
closed. Android itself shows them: here a stand-in for the Dart side keeps what it was
asked to plan."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenario, then, when

from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.importer import reservation_from_jsonld
from escale_core.passwords import MemoryPasswords
from escale_core.settings import DEPARTURE_REMINDERS, SettingsFile
from escale_core.store import InMemoryReservationStore
from escale_flet.phone_notify import PhoneReminders
from escale_flet.shell import WELCOMED, Shell
from escale_flet.testing import FakePage, walk

NOW = datetime.fromisoformat("2026-12-10T03:00:00+01:00")


class Android:
    """What the Dart side keeps: the reminders last planned."""

    def __init__(self) -> None:
        self.asked: list[list[dict[str, Any]]] = []

    async def plan(
        self, reminders: list[dict[str, Any]], tickets: list[dict[str, Any]] | None = None
    ) -> bool:
        self.asked.append(reminders)
        return True

    def planned(self) -> list[tuple[str, str, str]]:
        return [
            (
                datetime.fromtimestamp(m["at"] / 1000, UTC)
                .astimezone(NOW.tzinfo)
                .strftime("%H:%M"),
                m["title"],
                m["body"],
            )
            for m in self.asked[-1]
        ]


def train() -> dict[str, Any]:
    return {
        "@type": "TrainReservation",
        "reservationNumber": "T1",
        "reservationFor": {
            "@type": "TrainTrip",
            "trainNumber": "TGV 6613",
            "departureStation": {"@type": "TrainStation", "name": "Paris Gare de Lyon"},
            "departureTime": "2026-12-10T10:12:00+01:00",
            "arrivalStation": {"@type": "TrainStation", "name": "Lyon Part-Dieu"},
            "arrivalTime": "2026-12-10T12:10:00+01:00",
        },
    }


def flight(leaves: str = "07:15") -> dict[str, Any]:
    return {
        "@type": "FlightReservation",
        "reservationNumber": "F1",
        "reservationFor": {
            "@type": "Flight",
            "flightNumber": "1080",
            "airline": {"@type": "Airline", "iataCode": "AF"},
            "departureAirport": {"@type": "Airport", "iataCode": "CDG"},
            "departureTime": f"2026-12-10T{leaves}:00+01:00",
            "arrivalAirport": {"@type": "Airport", "iataCode": "LHR"},
            "arrivalTime": "2026-12-10T12:40:00+00:00",
        },
    }


class World:
    def __init__(self, tmp: Path, platform: ft.PagePlatform = ft.PagePlatform.ANDROID) -> None:
        self.settings = SettingsFile(tmp / "settings.json")
        self.settings.save_option(WELCOMED, True)
        self.store = InMemoryReservationStore()
        self.android = Android()
        self.page = FakePage(width=400, platform=platform)

    def keep(self, raw: dict[str, Any]) -> None:
        r = reservation_from_jsonld(raw, ())
        assert r is not None
        asyncio.run(self.store.add(None, [r]))

    def start(self) -> None:
        self.shell = Shell(
            store=self.store,
            clock=lambda: NOW,
            options=self.settings,
            account=Account(self.settings, MemoryPasswords(True), lambda *_: FakeNextcloud([])),
            reminders=PhoneReminders(self.android),
        )
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


@scenario("S041d.feature", "A train, Escale closed")
def test_a_train_escale_closed() -> None:
    pass


@scenario("S041d.feature", "Moved by an edit")
def test_moved_by_an_edit() -> None:
    pass


@given("a train at 10:12 from Paris Gare de Lyon, Escale opened once and closed")
def opened_once(world: World) -> None:
    world.keep(train())
    world.start()


@when("it is 09:42")
def at_0942(world: World) -> None:
    """Android shows what was planned at its time: what was planned is checked."""


@then('the phone shows "TGV 6613 leaves at 10:12" from Paris Gare de Lyon')
def shown(world: World) -> None:
    assert world.android.planned() == [
        ("09:42", "TGV 6613 leaves at 10:12", "From Paris Gare de Lyon")
    ]


@given("a reminder planned for a flight at 07:15")
def flight_planned(world: World) -> None:
    world.keep(flight("07:15"))
    world.start()
    assert [t for t, _, _ in world.android.planned()] == ["04:15"]


@when("the user moves the flight to 09:15")
def moved(world: World) -> None:
    [old] = asyncio.run(world.store.reservations())
    new = reservation_from_jsonld(flight("09:15"), ())
    assert new is not None
    asyncio.run(world.store.replace(old, new))
    asyncio.run(world.shell._regrouped(new))  # as the editor does after a save


@then("the reminder is planned for 06:15, and none remains at 04:15")
def replanned(world: World) -> None:
    assert [t for t, _, _ in world.android.planned()] == ["06:15"]


# --- around the scenarios ---


def test_off_in_preferences_clears_them(world: World) -> None:
    world.keep(train())
    world.start()
    world.settings.save_option(DEPARTURE_REMINDERS, False)
    asyncio.run(world.shell.plan_reminders())
    assert world.android.asked[-1] == []


def test_nothing_to_remind_asks_android_nothing(world: World) -> None:
    """No permission prompt for a phone with no departure coming."""
    world.start()
    assert world.android.asked == []


def test_the_same_reminders_are_not_planned_twice(world: World) -> None:
    world.keep(train())
    world.start()
    asyncio.run(world.shell.plan_reminders())
    assert len(world.android.asked) == 1


def test_no_reminders_on_the_desktop(tmp_path: Path) -> None:
    world = World(tmp_path, ft.PagePlatform.LINUX)
    world.keep(train())
    world.start()
    assert world.android.asked == []


def test_the_switch_is_in_preferences_on_a_phone(world: World) -> None:
    world.start()
    asyncio.run(world.shell.open_preferences())
    assert world.shell.preferences is not None
    found = [
        c
        for c in walk(world.shell.preferences.body)
        if isinstance(c, ft.Switch) and c.data == DEPARTURE_REMINDERS
    ]
    assert len(found) == 1 and found[0].value is True
