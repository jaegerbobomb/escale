"""S093 — a train's real times, kept on the device once it is over."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenario, then, when

from escale_core.importer import reservation_from_jsonld
from escale_core.settings import NetworkSources, SettingsFile
from escale_core.sources import TRANSIT_LIVE
from escale_core.store import InMemoryReservationStore
from escale_core.transitous import Live, Stop, from_kept, kept
from escale_flet.shell import WELCOMED, Shell
from escale_flet.testing import FakePage, walk
from escale_flet.timeline import segment_ref

LEAVES = datetime.fromisoformat("2026-12-02T10:12:00+01:00")
ARRIVES = datetime.fromisoformat("2026-12-02T12:10:00+01:00")


def train() -> Any:
    r = reservation_from_jsonld(
        {
            "@type": "TrainReservation",
            "reservationNumber": "T1",
            "reservationFor": {
                "@type": "TrainTrip",
                "trainNumber": "TGV 6613",
                "departureStation": {"@type": "TrainStation", "name": "Paris Gare de Lyon"},
                "arrivalStation": {"@type": "TrainStation", "name": "Lyon Part-Dieu"},
                "departureTime": LEAVES.isoformat(),
                "arrivalTime": ARRIVES.isoformat(),
            },
        },
        (),
    )
    assert r is not None
    return r


def back() -> Any:
    """The way back the next day: the trip is still the current one."""
    r = reservation_from_jsonld(
        {
            "@type": "TrainReservation",
            "reservationNumber": "T2",
            "reservationFor": {
                "@type": "TrainTrip",
                "trainNumber": "TGV 6620",
                "departureStation": {"@type": "TrainStation", "name": "Lyon Part-Dieu"},
                "arrivalStation": {"@type": "TrainStation", "name": "Paris Gare de Lyon"},
                "departureTime": (LEAVES + timedelta(days=1)).isoformat(),
                "arrivalTime": (ARRIVES + timedelta(days=1)).isoformat(),
            },
        },
        (),
    )
    assert r is not None
    return r


class Source:
    def __init__(self, late: timedelta) -> None:
        self.late = late

    async def live(self, r: Any) -> Live:
        if r.reference == "T2":
            return Live(True, departure=Stop(LEAVES, LEAVES, None))
        return Live(
            True,
            departure=Stop(LEAVES, LEAVES + self.late, "4"),
            arrival=Stop(ARRIVES, ARRIVES + self.late, None),
        )


class World:
    def __init__(self, folder: Path) -> None:
        self.settings = SettingsFile(folder / "settings.json")
        self.settings.save_option(WELCOMED, True)
        self.sources = NetworkSources(self.settings)
        self.sources.set(TRANSIT_LIVE, True)
        self.store = InMemoryReservationStore()
        asyncio.run(self.store.add(None, [train(), back()]))
        self.now = ARRIVES - timedelta(minutes=30)

    def open(self, live: Any = None) -> Shell:
        shell = Shell(
            store=self.store,
            clock=lambda: self.now,
            sources=self.sources,
            options=self.settings,
            live=live,
        )
        shell.mount(cast(ft.Page, FakePage(width=1000)))
        asyncio.run(shell.refresh())
        return shell


def lates(shell: Shell) -> list[int]:
    found = walk(shell.body)
    return [c.data["late"] for c in found if isinstance(c.data, dict) and "late" in c.data]


def expected_times(shell: Shell) -> list[str]:
    found = walk(shell.body)
    return [c.value for c in found if isinstance(c.data, dict) and "expected" in c.data]


@pytest.fixture
def world(tmp_path: Path) -> dict[str, Any]:
    return {"w": World(tmp_path)}


@scenario("S093.feature", "A late train, once over")
def test_a_late_train_once_over() -> None:
    pass


@scenario("S093.feature", "On time")
def test_on_time() -> None:
    pass


@given("a train booked to arrive at 12:10 that Transitous last expected at 13:00")
def late(world: dict[str, Any]) -> None:
    world["w"].open(Source(timedelta(minutes=50)))


@given("a train that Transitous last expected on time")
def on_time(world: dict[str, Any]) -> None:
    world["w"].open(Source(timedelta()))


@when("Escale is opened again after it arrived")
def reopened(world: dict[str, Any]) -> None:
    w: World = world["w"]
    w.now = ARRIVES + timedelta(hours=3)
    world["shell"] = w.open(None)  # nothing asked: what was kept only


@then('its detail says "Arrived 13:00 · 50 min late", and its card "50 min late"')
def says_late(world: dict[str, Any]) -> None:
    shell: Shell = world["shell"]
    [r] = [r for t in shell.trips for r in t.reservations if r.reference == "T1"]
    assert shell.tracking(r) == "Arrived 13:00 · 50 min late"
    assert 50 in lates(shell)


@then('its detail says "Arrived on time"')
def says_on_time(world: dict[str, Any]) -> None:
    shell: Shell = world["shell"]
    [r] = [r for t in shell.trips for r in t.reservations if r.reference == "T1"]
    assert shell.tracking(r) == "Arrived on time"


# --- around the scenarios ---


def test_kept_times_read_back() -> None:
    live = Live(
        True,
        departure=Stop(LEAVES, LEAVES + timedelta(minutes=5), "4", "Europe/Paris"),
        arrival=Stop(ARRIVES, None, None),
        cancelled=True,
    )
    data = kept(live)
    assert data is not None
    back_again = from_kept(data)
    assert back_again is not None
    assert back_again.departure == live.departure and back_again.arrival == live.arrival
    assert back_again.cancelled and back_again.tracked


def test_nothing_is_kept_of_an_untracked_train() -> None:
    assert kept(Live(False, "not covered")) is None


def test_kept_times_show_with_live_trains_off(tmp_path: Path) -> None:
    w = World(tmp_path)
    w.open(Source(timedelta(minutes=50)))
    w.sources.set(TRANSIT_LIVE, False)
    w.now = ARRIVES + timedelta(hours=3)
    shell = w.open(None)
    assert 50 in lates(shell)


def test_the_times_of_a_deleted_booking_are_dropped(tmp_path: Path) -> None:
    w = World(tmp_path)
    w.open(Source(timedelta(minutes=50)))
    [r] = [r for r in asyncio.run(w.store.reservations()) if r.reference == "T1"]
    assert segment_ref(r) in w.settings.real_times()
    asyncio.run(w.store.delete([r]))
    w.open(None)
    assert segment_ref(r) not in w.settings.real_times()


def test_a_late_train_still_running_shows_its_real_time_after_a_restart(tmp_path: Path) -> None:
    w = World(tmp_path)
    w.open(Source(timedelta(minutes=50)))
    w.now = ARRIVES + timedelta(minutes=20)  # not arrived yet; Escale restarted, offline
    shell = w.open(None)
    expected = [
        c.value for c in walk(shell.body) if isinstance(c.data, dict) and "expected" in c.data
    ]
    assert "13:00" in expected


class Counting(Source):
    asked = 0

    async def live(self, r: Any) -> Live:
        Counting.asked += r.reference == "T1"  # the way back, still to come, is followed
        return await super().live(r)


def test_past_its_date_transitous_is_no_longer_asked(tmp_path: Path) -> None:
    """Asked by the maintainer: once a train's date is past, opening it asks nothing."""
    w = World(tmp_path)
    w.now = ARRIVES + timedelta(days=2)
    Counting.asked = 0
    shell = w.open(Counting(timedelta()))
    [r] = [r for t in shell.trips for r in t.reservations if r.reference == "T1"]
    shell.open_detail(r)
    assert Counting.asked == 0
    assert shell.tracking(r) == "Over: Transitous is no longer asked"


def test_on_its_date_after_it_arrived_it_is_still_asked(tmp_path: Path) -> None:
    w = World(tmp_path)
    w.now = ARRIVES + timedelta(hours=5)  # 17:10, the same day
    Counting.asked = 0
    shell = w.open(Counting(timedelta()))
    [r] = [r for t in shell.trips for r in t.reservations if r.reference == "T1"]
    shell.open_detail(r)
    assert Counting.asked == 1
