"""S071 — Android's back button goes back one step in Escale before closing it."""

from __future__ import annotations

import asyncio
from datetime import datetime
from types import SimpleNamespace
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core.extraction import Document
from escale_core.importer import reservation_from_jsonld
from escale_core.store import InMemoryReservationStore
from escale_flet.demo import LONDON_TRIP
from escale_flet.shell import Shell, Tab
from escale_flet.testing import FakePage, FakeView

scenarios("S071.feature")


class World:
    def __init__(self) -> None:
        self.page = FakePage(width=400, platform=ft.PagePlatform.ANDROID)
        store = InMemoryReservationStore()
        found = [reservation_from_jsonld(e, ("d",)) for e in LONDON_TRIP]
        asyncio.run(store.add(Document("d", "t.pdf", "application/pdf"), [r for r in found if r]))
        self.shell = Shell(
            store=store, clock=lambda: datetime.fromisoformat("2026-07-08T07:00:00+02:00")
        )
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())

    @property
    def root(self) -> FakeView:
        return cast(FakeView, self.page.views[0])

    def back(self) -> None:
        handler = self.root.on_confirm_pop
        assert handler is not None
        asyncio.run(cast(Any, handler)(SimpleNamespace(control=self.root)))


@pytest.fixture
def world() -> World:
    return World()


@given("the detail of a booking of the current trip")
def detail(world: World) -> None:
    assert world.shell.trip is not None
    world.shell.open_detail(world.shell.trip.reservations[0])


@given('a trip opened from "My trips"')
def opened(world: World) -> None:
    world.shell.select(Tab.TRIPS)
    world.shell.open_trip(world.shell.trips[0])


@given("the timeline of the current trip")
def timeline(world: World) -> None:
    assert world.shell.selected == Tab.CURRENT and world.shell.detail is None


@when("the user presses Android's back button")
def press_back(world: World) -> None:
    world.back()


@then("the timeline of the trip is shown and the app stays open")
def back_to_timeline(world: World) -> None:
    assert world.shell.detail is None and world.shell.selected == Tab.CURRENT
    assert world.root.answers == [False]


@then("the list of trips is shown")
def back_to_list(world: World) -> None:
    assert world.shell.selected == Tab.TRIPS and world.shell.browsed is None
    assert world.root.answers == [False]


@then("the app closes")
def closes(world: World) -> None:
    assert world.root.answers == [True]


# --- details ---


def test_the_root_view_asks_before_leaving(world: World) -> None:
    assert world.root.can_pop is False


def test_a_ticket_closes_first(world: World) -> None:
    assert world.shell.trip is not None
    asyncio.run(world.shell.show_ticket(world.shell.trip.reservations[0]))
    world.back()
    assert world.shell.ticket is None and world.root.answers == [False]


def test_another_tab_goes_back_to_current(world: World) -> None:
    world.shell.select(Tab.TRIPS)
    world.back()
    assert world.shell.selected == Tab.CURRENT and world.root.answers == [False]
    world.back()
    assert world.root.answers == [False, True]
