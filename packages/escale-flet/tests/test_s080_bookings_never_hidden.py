"""S080 — no booking is hidden: a day without a time joins its trip, and a booking with
no date at all is listed on "My trips"."""

from __future__ import annotations

import asyncio
from datetime import datetime
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenario, then, when

from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.extraction import ExtractedReservation
from escale_core.importer import reservation_from_jsonld
from escale_core.passwords import MemoryPasswords
from escale_core.settings import SettingsFile
from escale_core.store import InMemoryReservationStore
from escale_flet.shell import Shell, Tab
from escale_flet.testing import FakePage, button, click, tagged, texts, walk

TOKEN = "aztecCode:M1DOE/JANE            EY5D95Y DSSCDGAF 0719 341Y033A0088 100"


def parsed(raw: dict[str, Any]) -> ExtractedReservation:
    r = reservation_from_jsonld(raw, ())
    assert r is not None
    return r


def boarding_pass() -> ExtractedReservation:
    return parsed(
        {
            "@type": "FlightReservation",
            "reservationNumber": "Y5D95Y",
            "underName": {"@type": "Person", "name": "JANE DOE"},
            "reservedTicket": {"@type": "Ticket", "ticketToken": TOKEN},
            "reservationFor": {
                "@type": "Flight",
                "airline": {"@type": "Airline", "iataCode": "AF"},
                "flightNumber": "719",
                "departureAirport": {"@type": "Airport", "iataCode": "DSS", "name": "Dakar"},
                "arrivalAirport": {"@type": "Airport", "iataCode": "CDG", "name": "Paris"},
                "departureDay": "2026-12-07",
            },
        }
    )


def no_date() -> ExtractedReservation:
    return parsed(
        {
            "@type": "FoodEstablishmentReservation",
            "reservationNumber": "T1",
            "reservationFor": {"@type": "FoodEstablishment", "name": "Chez Lulu"},
        }
    )


class World:
    def __init__(self, folder: Path) -> None:
        self.page = FakePage(width=1000)
        self.store = InMemoryReservationStore()
        account = Account(
            SettingsFile(folder / "s.json"), MemoryPasswords(), lambda *_: FakeNextcloud()
        )
        self.shell = Shell(
            store=self.store,
            account=account,
            clock=lambda: datetime.fromisoformat("2026-12-01T09:00:00+01:00"),
        )
        self.shell.mount(cast(ft.Page, self.page))

    def keep(self, *reservations: ExtractedReservation) -> None:
        asyncio.run(self.store.add(None, list(reservations)))
        asyncio.run(self.shell.refresh())

    def my_trips(self) -> list[str]:
        self.shell.select(Tab.TRIPS)
        return texts(self.page.views[0] if self.page.views else self.shell.body)

    def appbar_texts(self) -> list[str]:
        assert self.page.appbar is not None
        return texts(self.page.appbar)


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


@scenario("S080.feature", "A booking known only by its day joins its trip")
def test_a_booking_known_only_by_its_day_joins_its_trip() -> None:
    pass


@scenario("S080.feature", "A booking with no date at all can still be found")
def test_a_booking_with_no_date_at_all_can_still_be_found() -> None:
    pass


@given("a saved flight on 7 December known only by its day")
def saved_day_only(world: World) -> None:
    world.keep(boarding_pass())


@when('the user opens its trip from "My trips"')
def open_its_trip(world: World) -> None:
    world.shell.select(Tab.TRIPS)
    [trip] = world.shell.trips
    world.shell.open_trip(trip)


@then("its card shows 7 December without an hour")
def shows_day(world: World) -> None:
    shown = texts(world.shell.body)
    assert any("7 Dec" in t for t in shown)
    assert "--:--" in shown


@then("its full-screen ticket can be opened")
def ticket_opens(world: World) -> None:
    [trip] = world.shell.trips
    world.shell.open_detail(trip.reservations[0])
    click(button(world.shell.body, "Show Ticket"))
    assert world.shell.ticket is not None


@given("a saved booking with no date at all")
def saved_no_date(world: World) -> None:
    world.keep(no_date())


@when('the user opens "My trips"')
def opens_my_trips(world: World) -> None:
    world.shell.select(Tab.TRIPS)


@then('a "Without a date" card lists that booking')
def card_lists_it(world: World) -> None:
    card = tagged(world.shell.body, "undated_card")
    assert "Without a date · 1" in texts(card)
    click(card)
    assert "Chez Lulu" in texts(world.shell.body)


@then("from its detail it can be deleted")
def deleted_from_detail(world: World) -> None:
    row = tagged(world.shell.body, "undated_booking", 0)
    click(row)
    assert world.shell.detail is not None
    assert "Without a date" in world.appbar_texts()
    assert world.page.appbar is not None
    menu = tagged(world.page.appbar.actions, "booking_menu")
    assert [i.content.value for i in menu.items] == ["Add Document…", "Delete Booking…"]
    [item] = [i for i in menu.items if i.content.value == "Delete Booking…"]
    click(item)
    click(button(world.page.dialog, "Delete"))
    assert asyncio.run(world.store.reservations()) == ()
    assert world.shell.undated == ()
    assert not any(
        isinstance(c.data, dict) and "undated_card" in c.data for c in walk(world.shell.body)
    )


# --- details the scenarios do not spell out ---


def test_back_from_the_list_returns_to_my_trips(world: World) -> None:
    world.keep(no_date(), boarding_pass())
    world.shell.select(Tab.TRIPS)
    click(tagged(world.shell.body, "undated_card"))
    assert world.shell.undated_open
    assert world.page.appbar is not None
    menu = tagged(world.page.appbar.actions, "primary_menu")
    assert "Rename this trip…" not in [i.content.value for i in menu.items]
    assert asyncio.run(world.shell.back())
    assert not world.shell.undated_open
    assert any("trip_card" in c.data for c in walk(world.shell.body) if isinstance(c.data, dict))


def test_no_card_when_every_booking_has_a_date(world: World) -> None:
    world.keep(boarding_pass())
    world.shell.select(Tab.TRIPS)
    assert not any(
        isinstance(c.data, dict) and "undated_card" in c.data for c in walk(world.shell.body)
    )


def test_its_detail_says_its_day(world: World) -> None:
    world.keep(boarding_pass())
    [trip] = world.shell.trips
    world.shell.select(Tab.TRIPS)
    world.shell.open_trip(trip)
    world.shell.open_detail(trip.reservations[0])
    assert "Mon 7 Dec 2026 · time not known" in texts(world.shell.body)


def test_the_card_is_at_the_end_of_the_list_that_scrolls(world: World) -> None:
    world.keep(boarding_pass(), no_date())
    world.shell.select(Tab.TRIPS)
    sections = world.shell._trip_sections.content
    assert any(isinstance(c.data, dict) and "undated_card" in c.data for c in walk(sections))
