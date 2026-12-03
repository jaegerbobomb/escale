"""S012 — Train segment editor."""

from __future__ import annotations

import asyncio
import time
from collections.abc import Iterator
from dataclasses import fields
from datetime import datetime, timedelta
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core.extraction import Document
from escale_core.importer import reservation_from_jsonld
from escale_core.store import InMemoryReservationStore
from escale_core.transit_edit import TrainFields
from escale_flet.demo import LONDON_TRIP
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, button, click, tagged, texts, walk

scenarios("S012.feature")

TRAIN = LONDON_TRIP[0]
LEAVES = datetime.fromisoformat(TRAIN["reservationFor"]["departureTime"])


@pytest.fixture(autouse=True)
def paris(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("TZ", "Europe/Paris")
    time.tzset()
    yield
    monkeypatch.undo()
    time.tzset()


class World:
    def __init__(self) -> None:
        self.page = FakePage(width=1000)
        self.store = InMemoryReservationStore()
        r = reservation_from_jsonld(TRAIN, ("d",))
        assert r is not None
        asyncio.run(self.store.add(Document("d", "t.pdf", "application/pdf"), [r]))
        self.shell = Shell(store=self.store, clock=lambda: LEAVES - timedelta(hours=3))
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())

    def open_detail(self) -> None:
        assert self.shell.trip is not None
        self.shell.open_detail(self.shell.trip.reservations[0])

    def open_editor(self) -> None:
        assert self.page.appbar is not None
        click(tagged(self.page.appbar.actions, "edit", True))

    def type_in(self, name: str, value: str) -> None:
        field = tagged(self.page.dialog, "field", name)
        field.value = value
        field.on_change(None)


@pytest.fixture
def world() -> World:
    return World()


@given("the detail of a train with coach 12 seat 41")
def detail(world: World) -> None:
    world.open_detail()
    assert "Coach 12 · Seat 41" in texts(world.shell.body)


@when("the user edits the seat to 48 and saves")
def edit_and_save(world: World) -> None:
    world.open_editor()
    world.type_in("seat", "48")
    click(button(world.page.dialog, "Save"))


@when("the user edits the seat to 48 and cancels")
def edit_and_cancel(world: World) -> None:
    world.open_editor()
    world.type_in("seat", "48")
    click(button(world.page.dialog, "Cancel"))


@when("the user opens the editor")
def open_editor(world: World) -> None:
    world.open_editor()


@then("the detail shows coach 12 seat 48")
def shows_48(world: World) -> None:
    assert world.page.dialog is None
    assert "Coach 12 · Seat 48" in texts(world.shell.body)


@then("the detail shows coach 12 seat 41")
def shows_41(world: World) -> None:
    assert world.page.dialog is None
    assert "Coach 12 · Seat 41" in texts(world.shell.body)
    [train] = asyncio.run(world.store.reservations())
    assert train.raw["reservedTicket"]["ticketedSeat"]["seatNumber"] == "41"


@then("the change is queued for sync")
def queued(world: World) -> None:
    [outgoing] = asyncio.run(world.store.unsent())
    train = outgoing.reservation
    assert train.raw["reservedTicket"]["ticketedSeat"]["seatNumber"] == "48"


@then("no field edits real-time data (delay, live platform)")
def no_real_time(world: World) -> None:
    edited = {
        c.data["field"]
        for c in walk(world.page.dialog)
        if isinstance(c.data, dict) and "field" in c.data
    }
    assert edited == {f.name for f in fields(TrainFields)}
    assert not any("delay" in name or "live" in name for name in edited)


# --- details ---


def test_the_train_editor_has_kde_s_fields(world: World) -> None:
    world.open_detail()
    world.open_editor()
    dialog: Any = world.page.dialog
    shown = texts(dialog)
    assert "Edit Train" in shown
    for title in ("Train", "Departure", "Departure station address", "Arrival", "Seat"):
        assert title in shown
    values = {name: tagged(dialog, "field", name).value for name in ("number", "coach", "seat")}
    assert values == {"number": "IC 9014", "coach": "12", "seat": "41"}
    assert tagged(dialog, "field", "departure_platform").value == "4"


def test_a_train_can_be_added_by_hand(world: World) -> None:
    [menu] = [c for c in world.shell.add_button.controls if isinstance(c, ft.PopupMenuButton)]
    [item] = [i for i in menu.items if cast(ft.Text, i.content).value == "Add a booking…"]
    click(item)
    click(tagged(world.page.dialog, "manual_kind", "train"))
    assert "New Train" in texts(world.page.dialog)
    for name, value in (
        ("departure_name", "Lyon Part-Dieu"),
        ("departure_date", "2026-07-20"),
        ("departure_time", "07:04"),
        ("arrival_name", "Marseille Saint-Charles"),
        ("coach", "7"),
        ("seat", "64"),
    ):
        world.type_in(name, value)
    click(button(world.page.dialog, "Save"))
    trains = [r for r in asyncio.run(world.store.reservations()) if r.subject_of == ()]
    [train] = trains
    assert train.type == "TrainReservation"
    assert train.raw["reservedTicket"]["ticketedSeat"] == {
        "@type": "Seat",
        "seatNumber": "64",
        "seatSection": "7",
    }


def test_the_travellers_field_says_commas_separate_names(world: World) -> None:
    """Several travellers go in one field, split at commas (``editing.names``); the
    field says so, until S005 gives each traveller a place of their own."""
    world.open_detail()
    world.open_editor()
    field = tagged(world.page.dialog, "field", "under_name")
    assert field.label == "Travellers"
    assert "comma" in str(field.helper)
    assert field.value == "Jane Doe, Alex Martin"
