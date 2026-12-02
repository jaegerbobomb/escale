"""S038 — each segment says whether it is followed live, and "Refresh" says why not."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, cast

import flet as ft
from pytest_bdd import given, scenarios, then

from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.extraction import ExtractedReservation
from escale_core.importer import reservation_from_jsonld
from escale_core.passwords import MemoryPasswords
from escale_core.settings import NetworkSources, SettingsFile
from escale_core.sources import TRANSIT_LIVE
from escale_core.store import InMemoryReservationStore
from escale_core.transitous import Live, Stop
from escale_flet.demo import FLIGHT, LONDON_TRIP
from escale_flet.shell import WELCOMED, Shell
from escale_flet.testing import FakePage, tagged, texts

scenarios("S038.feature")

HOTEL = LONDON_TRIP[1]
TRAIN = LONDON_TRIP[0]
LEAVES = datetime.fromisoformat(TRAIN["reservationFor"]["departureTime"])
FLIES = datetime.fromisoformat(FLIGHT["reservationFor"]["departureTime"])


class FakeTransitous:
    def __init__(self, answer: Live) -> None:
        self.answer = answer
        self.asked: list[ExtractedReservation] = []

    async def live(self, r: ExtractedReservation) -> Live:
        self.asked.append(r)
        return self.answer


ON_TIME = Live(
    True,
    departure=Stop(LEAVES, LEAVES, "4"),
    arrival=Stop(LEAVES + timedelta(hours=2), LEAVES + timedelta(hours=2), None),
    real_time=True,
)


class World:
    def __init__(
        self,
        folder: Path,
        elements: list[dict[str, Any]],
        on: bool = True,
        answer: Live = ON_TIME,
        now: datetime = LEAVES - timedelta(hours=1),
    ) -> None:
        settings = SettingsFile(folder / "settings.json")
        settings.save_option(WELCOMED, True)
        sources = NetworkSources(settings)
        sources.set(TRANSIT_LIVE, on)
        store = InMemoryReservationStore()
        found = [reservation_from_jsonld(e, ()) for e in elements]
        asyncio.run(store.add(None, [r for r in found if r]))
        self.transitous = FakeTransitous(answer)
        self.page = FakePage(width=1000)
        self.shell = Shell(
            store=store,
            clock=lambda: now,
            sources=sources,
            options=settings,
            live=self.transitous,
            account=Account(settings, MemoryPasswords(), lambda *_: FakeNextcloud()),
        )
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())

    def detail_of(self, kind: str) -> list[str]:
        assert self.shell.trip is not None
        r = next(r for r in self.shell.trip.reservations if r.type == kind)
        self.shell.open_detail(r)
        return texts(self.shell.body)

    def refresh_button(self) -> Any:
        assert self.page.appbar is not None
        return tagged(self.page.appbar.actions, "refresh")


@given("a flight segment", target_fixture="world")
def flight(tmp_path: Path) -> World:
    return World(tmp_path, [FLIGHT], now=FLIES - timedelta(hours=2))


@given("a trip with only a flight and a hotel", target_fixture="world")
def flight_and_hotel(tmp_path: Path) -> World:
    hotel = dict(HOTEL)
    hotel["checkinTime"] = "2026-09-14T15:00:00+01:00"
    hotel["checkoutTime"] = "2026-09-16T11:00:00+01:00"
    return World(tmp_path, [FLIGHT, hotel], now=FLIES - timedelta(hours=2))


@then('it shows "Not tracked: flights are not followed yet"')
def flight_not_tracked(world: World) -> None:
    assert "Not tracked: flights are not followed yet" in world.detail_of("FlightReservation")


@then('"Refresh" is disabled and says why')
def disabled(world: World) -> None:
    button = world.refresh_button()
    assert button.disabled
    assert button.tooltip == "Nothing to refresh: no train or bus in this trip is followed live"
    assert world.transitous.asked == []


# --- details ---


def test_a_train_found_live_says_live(tmp_path: Path) -> None:
    world = World(tmp_path, LONDON_TRIP)
    assert "Live" in world.detail_of("TrainReservation")
    assert [r.type for r in world.transitous.asked] == ["TrainReservation", "TrainReservation"]


def test_refresh_asks_again(tmp_path: Path) -> None:
    world = World(tmp_path, LONDON_TRIP)
    asked = len(world.transitous.asked)
    button = world.refresh_button()
    assert not button.disabled and button.tooltip == "Refresh live data"
    asyncio.run(button.on_click(None))
    assert len(world.transitous.asked) > asked


def test_source_off_says_so_and_asks_nothing(tmp_path: Path) -> None:
    world = World(tmp_path, LONDON_TRIP, on=False)
    button = world.refresh_button()  # on the trip, not in a booking's detail
    assert button.disabled and "live trains are off" in button.tooltip
    shown = world.detail_of("TrainReservation")
    assert "Not tracked: live trains are off in Preferences" in shown
    assert world.transitous.asked == []


def test_a_train_transitous_does_not_know(tmp_path: Path) -> None:
    world = World(tmp_path, LONDON_TRIP, answer=Live(False, "not covered"))
    assert "Not tracked: Transitous does not know this train" in world.detail_of("TrainReservation")


def test_offline(tmp_path: Path) -> None:
    world = World(tmp_path, LONDON_TRIP, answer=Live(False, "offline"))
    assert "Not tracked: no network at the last refresh" in world.detail_of("TrainReservation")


def test_a_stay_says_nothing_about_live_data(tmp_path: Path) -> None:
    world = World(tmp_path, LONDON_TRIP)
    assert not any("tracked" in t or t == "Live" for t in world.detail_of("LodgingReservation"))


def test_past_trains_are_not_asked(tmp_path: Path) -> None:
    world = World(tmp_path, LONDON_TRIP, now=LEAVES + timedelta(days=5))
    assert world.transitous.asked == []
