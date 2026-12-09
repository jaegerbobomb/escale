"""S042b — a journey picked in the sheet goes in the trip, in place of the old train.

The provider is a fake ``JourneyPlanner`` (ADR-0014); the store is the in-memory one.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenario, then, when

from escale_core.connections import Journey, Query, Ride, Stop, guarded
from escale_core.importer import reservation_from_jsonld
from escale_core.outings import PENDING
from escale_core.replacement import replaced
from escale_core.settings import NetworkSources, SettingsFile
from escale_core.sources import TRANSIT_LIVE
from escale_core.stays import cancelled
from escale_core.store import InMemoryReservationStore
from escale_flet.connections_view import USE
from escale_flet.shell import WELCOMED, Shell
from escale_flet.testing import FakePage, button, click, tagged, texts, walk
from escale_flet.timeline import density, next_segment

BOOKED = datetime.fromisoformat("2026-12-09T08:00:00+01:00")
NOW = BOOKED - timedelta(minutes=30)
FIND = "Find another connection…"
OTHER = Journey(
    (
        Ride(
            "train",
            "TGV INOUI 6611",
            Stop("Paris Gare de Lyon", datetime.fromisoformat("2026-12-09T08:30:00Z")),
            Stop("Lyon Part-Dieu", datetime.fromisoformat("2026-12-09T10:31:00Z")),
        ),
    )
)


class Planner:
    def __init__(self) -> None:
        self.asked: list[Query] = []

    async def plan(self, query: Query) -> list[Journey]:
        self.asked.append(query)
        return [OTHER]


def train(cancelled: bool) -> dict[str, Any]:
    raw: dict[str, Any] = {
        "@type": "TrainReservation",
        "reservationNumber": "ABC123",
        "underName": {"@type": "Person", "name": "Jane Doe"},
        "reservationFor": {
            "@type": "TrainTrip",
            "trainNumber": "TGV 6607",
            "departureStation": {"@type": "TrainStation", "name": "Paris Gare de Lyon"},
            "departureTime": BOOKED.isoformat(),
            "arrivalStation": {"@type": "TrainStation", "name": "Lyon Part-Dieu"},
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
        self.page = FakePage(width=1000)
        self.store = InMemoryReservationStore()

    def start(self, cancelled: bool) -> None:
        r = reservation_from_jsonld(train(cancelled), ())
        assert r is not None
        asyncio.run(self.store.add(None, [r]))
        self.shell = Shell(
            store=self.store,
            clock=lambda: NOW,
            sources=self.sources,
            options=self.settings,
            planner=guarded(Planner(), lambda: self.sources.enabled(TRANSIT_LIVE), lambda: NOW),
        )
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())

    def sheet(self) -> ft.BottomSheet:
        assert isinstance(self.page.dialog, ft.BottomSheet)
        return self.page.dialog

    def pick_and_use(self) -> None:
        use = tagged(self.sheet(), "use_connection")
        assert use.disabled  # nothing picked yet
        click(tagged(self.sheet(), "picked", False))
        assert not tagged(self.sheet(), "use_connection").disabled
        click(button(self.sheet(), USE))

    def booking(self, number: str) -> Any:
        [r] = [
            r
            for r in asyncio.run(self.store.reservations())
            if r.raw["reservationFor"].get("trainNumber") == number
        ]
        return r


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


@scenario("S042b.feature", "Replace a cancelled train")
def test_replace_a_cancelled_train() -> None:
    pass


@scenario("S042b.feature", "Replace a missed connection")
def test_replace_a_missed_connection() -> None:
    pass


@given("a cancelled train")
def a_cancelled_train(world: World) -> None:
    world.start(cancelled=True)


@given("a train the user will miss")
def a_missed_train(world: World) -> None:
    world.start(cancelled=False)


@when("the user picks an alternative")
def picks(world: World) -> None:
    click(button(world.shell.body, FIND))
    world.pick_and_use()


@when("the user picks an alternative from its detail's menu")
def picks_from_menu(world: World) -> None:
    assert world.shell.trip is not None
    world.shell.open_detail(world.shell.trip.reservations[0])
    assert world.page.appbar is not None
    menu = tagged(world.page.appbar.actions, "booking_menu")
    click(next(i for i in menu.items if "Find Another Connection…" in texts(i.content)))
    world.pick_and_use()


@then("the timeline shows the new connection as planned")
def planned(world: World) -> None:
    new = world.booking("TGV INOUI 6611")
    assert new.raw["reservationStatus"] == PENDING
    assert "Planned" in texts(world.shell.body)
    assert "TGV INOUI 6611" in " ".join(texts(world.shell.body))
    assert "Connection added to the trip." in texts(world.page.dialog)


@then("the old train as replaced")
def old_replaced(world: World) -> None:
    old = world.booking("TGV 6607")
    assert replaced(old) and cancelled(old)
    assert old.raw.get("reservationNumber") == "ABC123"  # kept, for a refund
    assert density(old, NOW) == "compact"
    assert "Replaced" in texts(world.shell.body)
    assert FIND not in texts(world.shell.body)  # no red card, no action any more


@then("the old train is marked cancelled and replaced, and is not the next segment")
def not_next(world: World) -> None:
    old = world.booking("TGV 6607")
    assert replaced(old) and cancelled(old)
    assert world.shell.trip is not None
    upcoming = next_segment(world.shell.trip, NOW)
    assert upcoming is not None and upcoming.raw["reservationFor"]["trainNumber"] == (
        "TGV INOUI 6611"
    )


# --- around the scenarios ---


def test_a_replaced_train_has_no_find_another_connection(world: World) -> None:
    world.start(cancelled=True)
    click(button(world.shell.body, FIND))
    world.pick_and_use()
    assert world.shell.trip is not None
    old = world.booking("TGV 6607")
    world.shell.open_detail(old)
    assert world.page.appbar is not None
    menu = tagged(world.page.appbar.actions, "booking_menu")
    assert not [i for i in menu.items if "Find Another Connection…" in texts(i.content)]
    assert "Cancelled, replaced by another connection" in texts(world.shell.body)


def test_the_planned_train_says_so_in_its_detail(world: World) -> None:
    world.start(cancelled=True)
    click(button(world.shell.body, FIND))
    world.pick_and_use()
    world.shell.open_detail(world.booking("TGV INOUI 6611"))
    assert "Planned: no ticket yet" in texts(world.shell.body)


def test_closing_the_sheet_changes_nothing(world: World) -> None:
    world.start(cancelled=True)
    click(button(world.shell.body, FIND))
    click(tagged(world.sheet(), "picked", False))
    click(button(world.sheet(), "Close"))
    assert not replaced(world.booking("TGV 6607"))
    assert len([c for c in walk(world.shell.body) if isinstance(c, ft.Text)]) > 0


def test_a_replaced_train_moves_no_clock_and_crosses_no_border() -> None:
    """The replaced train no longer travels: only its replacement says "London time"."""
    from escale_core.replacement import marked_replaced, planned
    from escale_core.trips import group
    from escale_flet.timeline import trip_view

    raw = train(cancelled=True)
    raw["reservationFor"].update(
        departureStation={
            "@type": "TrainStation",
            "name": "Paris Gare du Nord",
            "address": {"@type": "PostalAddress", "addressCountry": "FR"},
        },
        arrivalStation={
            "@type": "TrainStation",
            "name": "London St Pancras",
            "address": {"@type": "PostalAddress", "addressCountry": "GB"},
        },
        departureTime="2026-12-09T08:01:00+01:00",
        arrivalTime="2026-12-09T09:30:00+00:00",
    )
    old = reservation_from_jsonld(raw, ())
    assert old is not None
    other = Journey(
        (
            Ride(
                "train",
                "ES 9016",
                Stop("Paris Gare du Nord", datetime.fromisoformat("2026-12-09T08:13:00Z")),
                Stop("London St Pancras", datetime.fromisoformat("2026-12-09T09:30:00Z")),
            ),
        )
    )
    [trip] = group([marked_replaced(old), *planned(other, old)])
    shown = texts(trip_view(trip, NOW))
    assert len([t for t in shown if t.endswith("time: 1 h behind")]) == 1
    assert shown.count("Entering United Kingdom") == 1
