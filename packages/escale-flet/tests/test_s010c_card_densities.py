"""S010c — Segment card densities: compact, detailed, disruption."""

from __future__ import annotations

import asyncio
import copy
from datetime import datetime, timedelta
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core.extraction import Document
from escale_core.importer import reservation_from_jsonld
from escale_core.store import InMemoryReservationStore
from escale_flet.demo import LONDON_TRIP
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, button, texts, walk

scenarios("S010c.feature")

OUT, HOTEL, BACK = LONDON_TRIP
LEAVES = datetime.fromisoformat(OUT["reservationFor"]["departureTime"])
ARRIVES = datetime.fromisoformat(OUT["reservationFor"]["arrivalTime"])
MANAGE = "https://www.eurostar.com/manage?pnr=ESC-T1"


def cancelled(element: dict[str, Any]) -> dict[str, Any]:
    gone = copy.deepcopy(element)
    gone["reservationStatus"] = "http://schema.org/ReservationCancelled"
    gone["potentialAction"] = {"@type": "UpdateAction", "target": MANAGE}
    return gone


class World:
    def __init__(self) -> None:
        self.page = FakePage(width=1000)
        self.store = InMemoryReservationStore()
        self.now = LEAVES - timedelta(hours=3)
        self.launched: list[str] = []

    def store_all(self, elements: list[dict[str, Any]]) -> None:
        found = [reservation_from_jsonld(e, ("d",)) for e in elements]
        asyncio.run(
            self.store.add(Document("d", "t.pdf", "application/pdf"), [r for r in found if r])
        )

    def show(self) -> Shell:
        async def launch(url: str) -> None:
            self.launched.append(url)

        self.shell = Shell(store=self.store, clock=lambda: self.now, launch=launch)
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())
        return self.shell

    def card(self, ref: str) -> Any:
        [found] = [
            c
            for c in walk(self.shell.body)
            if isinstance(c.data, dict) and c.data.get("segment") == ref
        ]
        return found


@pytest.fixture
def world() -> World:
    return World()


@given("a current trip with a cancelled train")
def with_cancelled(world: World) -> None:
    world.store_all([cancelled(OUT), HOTEL, BACK])


@given("a current trip whose first train has arrived")
def first_arrived(world: World) -> None:
    world.store_all(LONDON_TRIP)
    world.now = ARRIVES + timedelta(minutes=30)


@when('the "Current" tab is shown')
def shown(world: World) -> None:
    world.show()


@then('that train\'s card shows the cancellation and a "Manage booking" action')
def disruption(world: World) -> None:
    card = world.card("ESC-T1")
    assert card.data["density"] == "disruption"
    assert "CANCELLED" in texts(card)
    manage = button(card, "Manage booking on eurostar.com")
    asyncio.run(manage.on_click(None))
    assert world.launched == [MANAGE]


@then("that train's card is one line and the next one is detailed")
def compact(world: World) -> None:
    first = world.card("ESC-T1")
    assert first.data["density"] == "compact"
    assert "Coach 12 · Seat 41" not in texts(first)  # the detailed facts are gone
    assert world.card("ESC-H1").data["density"] == "detailed"
    assert world.card("ESC-H1").data["next"]


# --- details ---


def test_a_cancelled_booking_is_never_next(world: World) -> None:
    with_cancelled(world)
    world.show()
    assert not world.card("ESC-T1").data["next"]
    assert world.card("ESC-H1").data["next"]


def test_a_cancelled_booking_without_a_link_shows_the_cancellation_only(world: World) -> None:
    gone = cancelled(OUT)
    del gone["potentialAction"]
    world.store_all([gone, HOTEL, BACK])
    world.show()
    card = world.card("ESC-T1")
    assert card.data["density"] == "disruption"
    assert not any(t.startswith("Manage booking") for t in texts(card))


def test_a_finished_cancelled_booking_stays_compact_and_says_so(world: World) -> None:
    world.store_all([cancelled(OUT), HOTEL, BACK])
    world.now = ARRIVES + timedelta(minutes=30)
    world.show()
    card = world.card("ESC-T1")
    assert card.data["density"] == "compact"
    assert "Cancelled" in texts(card)


def test_a_compact_card_still_opens_its_detail(world: World) -> None:
    first_arrived(world)
    world.show()
    world.card("ESC-T1").on_click(None)
    assert world.shell.detail is not None and world.shell.detail.reference == "ESC-T1"


def test_before_the_trip_every_card_is_detailed(world: World) -> None:
    world.store_all(LONDON_TRIP)
    world.show()
    assert {world.card(r).data["density"] for r in ("ESC-T1", "ESC-H1", "ESC-T2")} == {"detailed"}
