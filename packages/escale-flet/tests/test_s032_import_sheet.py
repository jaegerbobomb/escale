"""S032 (#136) — the import sheet names the kind of group a new booking starts."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenario, then, when

from escale_core.adapters.fake_extractor import FakeExtractor
from escale_core.importer import Importer
from escale_core.store import InMemoryReservationStore
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, button, click, texts

FILE = Path(__file__).parents[2] / "escale-core" / "tests" / "data" / "train-booking.html"


def concert(start: str = "2027-03-13T21:00:00") -> dict[str, Any]:
    return {
        "@type": "EventReservation",
        "reservationNumber": f"C-{start}",
        "reservationFor": {
            "@type": "Event",
            "name": "Concert at the Philharmonie",
            "startDate": f"{start}+01:00",
            "location": {
                "@type": "Place",
                "name": "Philharmonie",
                "address": {"@type": "PostalAddress", "addressLocality": "Paris"},
            },
        },
    }


def stay() -> dict[str, Any]:
    return {
        "@type": "LodgingReservation",
        "reservationNumber": "H1",
        "reservationFor": {
            "@type": "LodgingBusiness",
            "name": "Hôtel du Nord",
            "address": {"@type": "PostalAddress", "addressLocality": "Paris"},
        },
        "checkinTime": "2027-03-13T15:00:00+01:00",
        "checkoutTime": "2027-03-14T11:00:00+01:00",
    }


class World:
    def __init__(self) -> None:
        self.page = FakePage(width=1000)
        self.store = InMemoryReservationStore()
        self.found: list[dict[str, Any]] = []

    def imports(self, found: list[dict[str, Any]]) -> list[str]:
        """The import sheet's texts for a file in which the extractor finds ``found``."""

        async def choose_file() -> Path | None:
            return FILE

        shell = Shell(importer=Importer(FakeExtractor(found), self.store), choose_file=choose_file)
        shell.mount(cast(ft.Page, self.page))
        asyncio.run(shell.start_import())
        return texts(self.page.dialog)

    def keep(self, found: list[dict[str, Any]]) -> None:
        """Bookings already saved."""
        self.imports(found)
        click(button(self.page.dialog, "Add to outing"))


@pytest.fixture
def world() -> World:
    return World()


@scenario("S032.feature", "A concert on its own is offered as a new outing")
def test_a_concert_on_its_own_is_offered_as_a_new_outing() -> None:
    pass


@given("no trip and no outing")
def nothing_saved(world: World) -> None:
    assert asyncio.run(world.store.reservations()) == ()


@when("the user imports a concert booking for an evening, with no stay and no journey")
def imports_a_concert(world: World) -> None:
    world.found = [concert()]


@then('the import sheet says "Add to: New outing"')
def says_new_outing(world: World) -> None:
    shown = world.imports(world.found)
    assert "New outing" in shown
    assert "New trip" not in shown


@then('its button says "Add to outing"')
def button_says_add_to_outing(world: World) -> None:
    assert button(world.page.dialog, "Add to outing") is not None
    assert "Add to trip" not in texts(world.page.dialog)


# --- details the scenario does not spell out ---


def test_a_stay_is_still_offered_as_a_new_trip() -> None:
    shown = World().imports([stay()])
    assert "New trip" in shown
    assert "New outing" not in shown
    assert "Add to trip" in shown


def test_a_concert_after_a_saved_dinner_names_the_outing() -> None:
    world = World()
    dinner = {
        "@type": "FoodEstablishmentReservation",
        "reservationNumber": "D1",
        "startTime": "2027-03-13T19:00:00+01:00",
        "reservationFor": {
            "@type": "FoodEstablishment",
            "name": "Le Grand Café",
            "address": {"@type": "PostalAddress", "addressLocality": "Paris"},
        },
    }
    world.keep([dinner])
    shown = world.imports([concert()])
    assert "New outing" not in shown and "New trip" not in shown
    assert any("Le Grand Café" in t for t in shown)
