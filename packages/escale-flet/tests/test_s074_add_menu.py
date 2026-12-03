"""S074 — the "Add" menu follows the page; "New trip…" plans a trip by its days."""

from __future__ import annotations

import asyncio
from datetime import datetime
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, parsers, scenario, then, when

from escale_core.importer import reservation_from_jsonld
from escale_core.store import InMemoryReservationStore
from escale_flet.shell import Shell, Tab
from escale_flet.testing import FakePage, button, click, tagged, texts

LONDON_STAY = {
    "@type": "LodgingReservation",
    "checkinTime": "2026-12-07T15:00:00+00:00",
    "checkoutTime": "2026-12-10T11:00:00+00:00",
    "reservationFor": {
        "@type": "LodgingBusiness",
        "name": "The Lodge",
        "address": {"@type": "PostalAddress", "addressLocality": "London"},
    },
}


@scenario("S074.feature", "The menu in a trip")
def test_the_menu_in_a_trip() -> None:
    pass


@scenario("S074.feature", "The menu on Current with no trip")
def test_the_menu_on_current_with_no_trip() -> None:
    pass


@scenario("S074.feature", "The menu in My trips")
def test_the_menu_in_my_trips() -> None:
    pass


@scenario("S074.feature", "The planned trip's card goes once a booking joins")
def test_the_planned_trips_card_goes_once_a_booking_joins() -> None:
    pass


@scenario("S074.feature", "The last day before the first")
def test_the_last_day_before_the_first() -> None:
    pass


class World:
    def __init__(self, width: float = 1000) -> None:
        self.page = FakePage(width=width)
        self.store = InMemoryReservationStore()
        self.shell: Shell
        self.shown: list[str] = []

    def start(self, *bookings: dict[str, Any]) -> None:
        for raw in bookings:
            found = reservation_from_jsonld(raw, ())
            assert found is not None
            asyncio.run(self.store.add(None, [found]))
        self.shell = Shell(
            store=self.store, clock=lambda: datetime.fromisoformat("2026-12-03T09:00:00+00:00")
        )
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())

    def menu(self) -> Any:
        assert self.page.appbar is not None
        return tagged(self.page.appbar.leading, "add_menu")

    def entries(self) -> list[str]:
        return [cast(ft.Text, i.content).value for i in self.menu().items]

    def choose(self, entry: str) -> Any:
        [item] = [i for i in self.menu().items if cast(ft.Text, i.content).value == entry]
        click(item)
        return self.page.dialog


@pytest.fixture
def world() -> World:
    return World()


@given('the trip "London" is on the Current page')
def london(world: World) -> None:
    world.start(LONDON_STAY)
    assert world.shell.trip is not None and world.shell.trip.name == "London"


@given("no trip is current or upcoming")
def no_trip(world: World) -> None:
    world.start()


@given("the My trips page shows the list of trips")
def my_trips(world: World) -> None:
    world.start(LONDON_STAY)
    world.shell.select(Tab.TRIPS)
    assert world.shell.browsed is None


@when('the user opens the "Add" menu')
@when('the user opens the "Add" menu on the Current page')
def open_menu(world: World) -> None:
    world.shown = world.entries()


@then(parsers.re(r"it offers (?P<listed>.+)"))
def offers(world: World, listed: str) -> None:
    wanted = [part.strip('" ') for part in listed.replace(" and ", ", ").split(", ")]
    assert world.shown == wanted


@given('the "New trip" window')
def new_trip_window(world: World) -> None:
    world.start()
    world.choose("New trip…")
    assert tagged(world.page.dialog, "new_trip") is not None


@when("the user sets the first day to 12 December and the last to 7 December")
def wrong_days(world: World) -> None:
    dialog = world.page.dialog
    name = tagged(dialog, "field", "trip_name")
    name.value = "Scotland"
    tagged(dialog, "field", "trip_first").value = "2026-12-12"
    last = tagged(dialog, "field", "trip_last")
    last.value = "2026-12-07"
    last.on_change(None)


@then('"Create" is disabled and the window says the last day comes after the first')
def refused(world: World) -> None:
    assert button(world.page.dialog, "Create").disabled
    assert "The last day comes after the first." in texts(world.page.dialog)


# --- details ---


def test_create_a_trip_and_see_it() -> None:
    world = World()
    world.start()
    dialog = world.choose("New trip…")
    assert tagged(dialog, "field", "trip_first").value == "2026-12-03"  # today
    assert tagged(dialog, "field", "trip_last").value == "2026-12-03"
    create = button(dialog, "Create")
    assert create.disabled  # no name yet
    name = tagged(dialog, "field", "trip_name")
    name.value = "Scotland"
    tagged(dialog, "field", "trip_first").value = "2026-12-07"
    tagged(dialog, "field", "trip_last").value = "2026-12-12"
    name.on_change(None)
    assert not create.disabled
    click(create)
    assert world.shell.selected == Tab.TRIPS
    browsed = world.shell.browsed
    assert browsed is not None and (browsed.name, browsed.kind) == ("Scotland", "trip")
    assert "Mon 7 Dec to Sat 12 Dec · planned" in texts(world.shell.body)
    assert any("Planned Scotland, Mon 7 Dec to Sat 12 Dec." in t for t in texts(world.page.dialog))


def test_a_trip_opened_from_my_trips_has_the_trip_menu() -> None:
    world = World()
    world.start(LONDON_STAY)
    world.shell.select(Tab.TRIPS)
    assert world.shell.trip is not None
    world.shell.open_trip(world.shell.trip)
    assert world.page.appbar is not None
    assert tagged(world.page.appbar.leading, "back", "trips") is not None  # "Add" beside it
    assert world.entries() == ["Import a file…", "Scan or paste…", "Add a booking…"]


def test_statistics_has_my_trips_menu() -> None:
    world = World()
    world.start(LONDON_STAY)
    world.shell.select(Tab.STATISTICS)
    assert world.entries() == ["Import a file…", "New trip…", "New outing…"]


def test_the_compact_menu_follows_the_page_too() -> None:
    world = World(width=400)
    world.start(LONDON_STAY)
    assert world.menu() is world.shell.add_menu_compact
    assert world.entries() == ["Import a file…", "Scan or paste…", "Add a booking…"]
    world.shell.select(Tab.TRIPS)
    assert world.entries() == ["Import a file…", "New trip…", "New outing…"]


def test_on_a_phone_new_trip_is_a_sheet_and_follows_the_window(tmp_path: Path) -> None:
    world = World(width=400)
    world.start()
    dialog = world.choose("New trip…")
    assert isinstance(dialog, ft.BottomSheet)
    tagged(dialog, "field", "trip_name").value = "Scotland"
    world.shell.resize(1000)
    assert isinstance(world.page.dialog, ft.AlertDialog)
    assert tagged(world.page.dialog, "field", "trip_name").value == "Scotland"


def _planned_scotland(world: World, *, with_stay: bool) -> Any:
    from datetime import date
    from zoneinfo import ZoneInfo

    from escale_core.outings import create_trip

    world.start()
    zone = ZoneInfo("Europe/London")
    asyncio.run(create_trip(world.store, "Scotland", date(2026, 12, 7), date(2026, 12, 12), zone))
    if with_stay:
        stay = reservation_from_jsonld(
            {**LONDON_STAY, "checkinTime": "2026-12-08T15:00:00+00:00"}, ()
        )
        assert stay is not None
        asyncio.run(world.store.add(None, [stay]))
    asyncio.run(world.shell.refresh())
    [trip] = world.shell.trips
    return trip


def _icons(control: Any) -> list[Any]:
    from escale_flet.testing import walk

    return [c.icon for c in walk(control) if isinstance(c, ft.Icon)]


def test_an_empty_planned_trip_shows_a_suitcase() -> None:
    from escale_flet.timeline import trip_view
    from escale_flet.trips_view import trip_card

    world = World()
    trip = _planned_scotland(world, with_stay=False)
    now = datetime.fromisoformat("2026-12-03T09:00:00+00:00")
    view = trip_view(trip, now)
    assert "Mon 7 Dec to Sat 12 Dec · planned" in texts(view)
    assert ft.Icons.LUGGAGE_OUTLINED in _icons(view)
    assert ft.Icons.LOCAL_ACTIVITY_OUTLINED not in _icons(view)
    card = trip_card(trip, lambda _: None)
    assert ft.Icons.LUGGAGE_OUTLINED in _icons(card)
    assert "Planned" in texts(card)
    from escale_flet.testing import walk

    empty = [c for c in walk(card) if isinstance(c, ft.Row) and not c.controls]
    assert not empty  # no pill of kinds when nothing is booked


def test_a_planned_trip_hides_its_card_once_a_booking_joins() -> None:
    from escale_flet.timeline import jump_entries, trip_view
    from escale_flet.trips_view import trip_card

    world = World()
    trip = _planned_scotland(world, with_stay=True)
    assert trip.name == "Scotland" and len(trip.reservations) == 2
    now = datetime.fromisoformat("2026-12-03T09:00:00+00:00")
    shown = texts(trip_view(trip, now))
    assert not any("planned" in t for t in shown)
    assert "The Lodge" in shown
    assert not any("planned" in t for t in texts(ft.Column(jump_entries(trip, lambda _: None))))
    card = texts(trip_card(trip, lambda _: None))
    assert "1 segment" in card


@given('the planned trip "Scotland" from 7 to 12 December')
def planned_scotland(world: World) -> None:
    _planned_scotland(world, with_stay=False)


@when("a stay in Edinburgh from 8 to 10 December is added")
def edinburgh(world: World) -> None:
    stay = reservation_from_jsonld(
        {
            **LONDON_STAY,
            "checkinTime": "2026-12-08T15:00:00+00:00",
            "reservationFor": {
                "@type": "LodgingBusiness",
                "name": "Old Town Rooms",
                "address": {"@type": "PostalAddress", "addressLocality": "Edinburgh"},
            },
        },
        (),
    )
    assert stay is not None
    asyncio.run(world.store.add(None, [stay]))
    asyncio.run(world.shell.refresh())


@then("the trip's timeline shows the stay and no planned card")
def no_planned_card(world: World) -> None:
    from escale_flet.timeline import trip_view

    [trip] = world.shell.trips
    shown = texts(trip_view(trip, datetime.fromisoformat("2026-12-03T09:00:00+00:00")))
    assert "Old Town Rooms" in shown
    assert not any("planned" in t for t in shown)
