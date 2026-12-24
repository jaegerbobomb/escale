"""S092 — the platform Transitous gives, kept in the booking and told."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenario, then, when

from escale_core.importer import reservation_from_jsonld
from escale_core.notifications import Notice
from escale_core.settings import NetworkSources, SettingsFile
from escale_core.sources import TRANSIT_LIVE
from escale_core.store import InMemoryReservationStore
from escale_core.transitous import Live, Stop, with_platforms
from escale_flet.shell import WELCOMED, Shell
from escale_flet.testing import FakePage

LEAVES = datetime.fromisoformat("2026-12-02T10:12:00+01:00")
ARRIVES = LEAVES + timedelta(hours=2)


def train(platform: str | None) -> Any:
    trip: dict[str, Any] = {
        "@type": "TrainTrip",
        "trainNumber": "TGV 6613",
        "departureStation": {"@type": "TrainStation", "name": "Paris Gare de Lyon"},
        "arrivalStation": {"@type": "TrainStation", "name": "Lyon Part-Dieu"},
        "departureTime": LEAVES.isoformat(),
        "arrivalTime": ARRIVES.isoformat(),
    }
    if platform:
        trip["departurePlatform"] = platform
    r = reservation_from_jsonld(
        {"@type": "TrainReservation", "reservationNumber": "T1", "reservationFor": trip}, ()
    )
    assert r is not None
    return r


class Given:
    """Transitous as a stand-in: the departure on ``platform``, arrival on B."""

    def __init__(self, platform: str) -> None:
        self.platform = platform

    async def live(self, r: Any) -> Live:
        return Live(
            True,
            departure=Stop(LEAVES, LEAVES, self.platform),
            arrival=Stop(ARRIVES, ARRIVES, "B"),
        )


class Told:
    def __init__(self) -> None:
        self.notices: list[Notice] = []

    async def notify(self, notice: Notice) -> None:
        self.notices.append(notice)


class World:
    def __init__(self, folder: Path, booked: str | None, given_platform: str) -> None:
        settings = SettingsFile(folder / "settings.json")
        settings.save_option(WELCOMED, True)
        sources = NetworkSources(settings)
        sources.set(TRANSIT_LIVE, True)
        self.store = InMemoryReservationStore()
        asyncio.run(self.store.add(None, [train(booked)]))
        self.told = Told()
        self.given = Given(given_platform)
        self.shell = Shell(
            store=self.store,
            clock=lambda: LEAVES - timedelta(hours=1),
            sources=sources,
            options=settings,
            live=self.given,
            notifier=self.told,
        )
        self.shell.mount(cast(ft.Page, FakePage(width=1000)))

    def booked(self) -> dict[str, Any]:
        [r] = asyncio.run(self.store.reservations())
        return dict(r.raw["reservationFor"])

    def lines(self) -> list[str]:
        return [line for n in self.told.notices for line in n.lines]


@pytest.fixture
def world(tmp_path: Path) -> dict[str, Any]:
    return {"folder": tmp_path}


@scenario("S092.feature", "The platform appears")
def test_the_platform_appears() -> None:
    pass


@scenario("S092.feature", "The platform changes")
def test_the_platform_changes() -> None:
    pass


@given("a followed train whose booking has no platform")
def no_platform(world: dict[str, Any]) -> None:
    world["booked"] = None


@given("a followed train booked from platform 4")
def platform_4(world: dict[str, Any]) -> None:
    world["booked"] = "4"


@when("Transitous gives platform 4 for its departure")
def gives_4(world: dict[str, Any]) -> None:
    world["w"] = World(world["folder"], world["booked"], "4")
    asyncio.run(world["w"].shell.refresh())


@when("Transitous gives platform 7")
def gives_7(world: dict[str, Any]) -> None:
    world["w"] = World(world["folder"], world["booked"], "7")
    asyncio.run(world["w"].shell.refresh())


@then('the booking leaves from platform 4, and a notification says "Leaves from platform 4"')
def appeared(world: dict[str, Any]) -> None:
    w: World = world["w"]
    assert w.booked()["departurePlatform"] == "4"
    assert w.lines() == ["Leaves from platform 4"]


@then('the booking leaves from platform 7, and a notification says "Platform now 7"')
def changed(world: dict[str, Any]) -> None:
    w: World = world["w"]
    assert w.booked()["departurePlatform"] == "7"
    assert w.lines() == ["Platform now 7"]


# --- around the scenarios ---


def test_the_arrival_platform_is_kept_too() -> None:
    raw = with_platforms(train(None), Live(True, arrival=Stop(ARRIVES, ARRIVES, "B")))
    assert raw is not None and raw["reservationFor"]["arrivalPlatform"] == "B"


def test_the_same_platform_writes_nothing_and_tells_nothing_again(tmp_path: Path) -> None:
    w = World(tmp_path, "4", "4")
    asyncio.run(w.shell.refresh())
    asyncio.run(w.shell.load_live())
    assert w.lines() == []


def test_nothing_is_written_while_live_trains_are_off() -> None:
    assert with_platforms(train(None), Live(False, "off")) is None
