"""S075b — A shared place for a booking."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core.extraction import Document, ExtractionResult
from escale_core.importer import reservation_from_jsonld
from escale_core.store import InMemoryReservationStore
from escale_flet.import_sheet import confirmation_sheet, fit_sheet
from escale_flet.shared_view import place_sheet
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, button, click, tagged, texts

scenarios("S075b.feature")

START = datetime.fromisoformat("2027-07-08T16:00:00+00:00")
COMAPS = "Réserve de Bandia\ngeo:14.5891,-17.0094?q=14.5891,-17.0094(Réserve de Bandia)"
USE = "Use for a booking…"


class World:
    def __init__(self) -> None:
        self.page = FakePage(width=1000)
        self.store = InMemoryReservationStore()

    def event(self, **venue: Any) -> None:
        element = {
            "@type": "EventReservation",
            "reservationNumber": "E1",
            "reservationFor": {
                "@type": "Event",
                "name": "Safari",
                "startDate": START.isoformat(),
                "location": {"@type": "Place", "name": "Réserve naturelle de Bandia", **venue},
            },
        }
        r = reservation_from_jsonld(element, ("d",))
        assert r is not None
        asyncio.run(self.store.add(Document("d", "e.pdf", "application/pdf"), [r]))

    def share(self) -> None:
        self.shell = Shell(store=self.store, clock=lambda: START - timedelta(hours=3))
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())
        asyncio.run(self.shell.read_shared(COMAPS))

    def venue(self) -> dict[str, Any]:
        [r] = asyncio.run(self.store.reservations())
        place = r.raw["reservationFor"]["location"]
        assert isinstance(place, dict)
        return place


@pytest.fixture
def world() -> World:
    return World()


@given('the current trip has an event at "Réserve naturelle de Bandia" with no coordinates')
def bandia(world: World) -> None:
    world.event()


@given("every booking of the current trip has coordinates")
def located(world: World) -> None:
    world.event(geo={"@type": "GeoCoordinates", "latitude": 14.5, "longitude": -17.0})


@when('the user shares a CoMaps place and chooses "Use for a booking…", then the event')
def use_for_the_event(world: World) -> None:
    world.share()
    click(button(world.page.dialog, USE))
    assert "Safari" in texts(world.page.dialog)
    assert "Event · Thu 8 Jul · 16:00" in texts(world.page.dialog)
    asyncio.run(tagged(world.page.dialog, "place_for", 0).on_click(None))


@when("the user shares a CoMaps place")
def shares(world: World) -> None:
    world.share()


@then("the event's place has the shared place's coordinates")
def has_coordinates(world: World) -> None:
    venue = world.venue()
    assert venue["geo"]["latitude"] == pytest.approx(14.5891)
    assert venue["name"] == "Réserve naturelle de Bandia"  # its own name stays
    assert all(isinstance(d, ft.SnackBar) for d in world.page.dialogs)  # sheets closed
    assert "Place added to Safari" in texts(world.page.dialog)
    assert world.shell.detail is not None  # the event's detail, with its map action
    assert "Open in a map app" in texts(world.shell.body)


@then('the sheet does not offer "Use for a booking…"')
def not_offered(world: World) -> None:
    assert USE not in texts(world.page.dialog)
    assert "Add as a stay" in texts(world.page.dialog)


@when("the user shares a CoMaps place in a window 380 px wide")
def shares_on_a_phone(world: World) -> None:
    world.page = FakePage(width=380)
    world.share()


def actions(sheet: Any) -> tuple[type, list[str]]:
    """The layout holding a sheet's actions, and their labels in that order."""
    holder = tagged(sheet, "sheet_actions").content
    return type(holder), [c.content for c in holder.controls]


@then(
    'the actions are stacked, as wide as the sheet: "Add as a stay", "Use for a booking…", "Cancel"'
)
def stacked(world: World) -> None:
    layout = tagged(world.page.dialog, "sheet_actions").content
    assert isinstance(layout, ft.Column)
    assert layout.horizontal_alignment == ft.CrossAxisAlignment.STRETCH
    assert actions(world.page.dialog)[1] == ["Add as a stay", USE, "Cancel"]
    assert isinstance(button(world.page.dialog, USE), ft.OutlinedButton)


def test_the_actions_follow_the_width(world: World) -> None:
    world.event()
    world.share()
    assert actions(world.page.dialog) == (ft.Row, ["Cancel", USE, "Add as a stay"])
    world.page.resize(380)
    assert actions(world.page.dialog) == (ft.Column, ["Add as a stay", USE, "Cancel"])
    world.page.resize(1000)
    assert actions(world.page.dialog)[0] is ft.Row


def test_every_import_sheet_stacks_its_actions() -> None:
    sheet = confirmation_sheet(ExtractionResult(None, error="Damaged"), print, print, print)
    fit_sheet(sheet, narrow=True)
    assert actions(sheet) == (ft.Column, ["Add a booking", "Cancel"])


def test_the_actions_stay_in_view_when_the_sheet_scrolls() -> None:
    sheet = confirmation_sheet(ExtractionResult(None, error="Damaged"), print, print, print)
    body = tagged(sheet, "sheet_body")
    assert body.scroll == ft.ScrollMode.AUTO
    with pytest.raises(LookupError):  # the actions are under the scrolling part
        tagged(body, "sheet_actions")
    tagged(sheet, "sheet_actions")


def test_add_a_booking_is_the_main_action() -> None:
    for result in (
        ExtractionResult(None, error="Damaged"),
        ExtractionResult(Document("d", "t.pdf", "application/pdf")),
    ):
        sheet = confirmation_sheet(result, print, print, print)
        assert isinstance(button(sheet, "Add a booking"), ft.FilledButton)
    nothing = place_sheet(None, print, print, print)
    assert isinstance(button(nothing, "Add a booking"), ft.FilledButton)
