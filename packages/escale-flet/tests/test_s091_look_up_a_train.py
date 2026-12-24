"""S091 — a new train filled from its number, its day and its departure station."""

from __future__ import annotations

import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import Any, cast
from urllib.parse import urlparse

import flet as ft
import pytest
from pytest_bdd import given, scenario, then, when

from escale_core.settings import NetworkSources, SettingsFile
from escale_core.sources import TRANSIT_LIVE
from escale_core.store import InMemoryReservationStore
from escale_core.transit_edit import new_train
from escale_core.transitous import Transitous
from escale_flet.shell import LOOK_UP_OFF, WELCOMED, Shell
from escale_flet.testing import FakePage, tagged, texts

DATA = Path(__file__).parents[2] / "escale-core" / "tests" / "data" / "transitous"


class Server:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def __call__(self, url: str, headers: dict[str, str]) -> Any:
        endpoint = urlparse(url).path.rsplit("/", 1)[-1]
        self.calls.append(endpoint)
        if "pageCursor" in url:
            return {"stopTimes": []}
        name = {
            "reverse-geocode": "reverse-paris-montparnasse.json",
            "stoptimes": "stoptimes-paris-montparnasse-long-distance.json",
            "trip": "trip-tgv-8905.json",
        }[endpoint]
        return json.loads((DATA / name).read_text())


class World:
    def __init__(self, folder: Path, on: bool = True, width: int = 1000) -> None:
        settings = SettingsFile(folder / "settings.json")
        settings.save_option(WELCOMED, True)
        sources = NetworkSources(settings)
        sources.set(TRANSIT_LIVE, on)
        self.server = Server()
        self.page = FakePage(width=width)
        self.shell = Shell(
            store=InMemoryReservationStore(),
            clock=lambda: datetime.fromisoformat("2026-12-20T10:00:00+01:00"),
            sources=sources,
            options=settings,
            live=Transitous(self.server, allowed=lambda: sources.enabled(TRANSIT_LIVE)),
        )
        self.shell.mount(cast(ft.Page, self.page))
        self.shell.new_booking(new_train())
        self.editor = self.page.dialog

    def type(self, **values: str) -> None:
        for name, value in values.items():
            tagged(self.editor, "field", name).value = value

    def value(self, name: str) -> str:
        return str(tagged(self.editor, "field", name).value or "")

    def look_up(self) -> None:
        asyncio.run(tagged(self.editor, "find", "number").on_click(None))


@pytest.fixture
def world(tmp_path: Path) -> dict[str, Any]:
    return {"folder": tmp_path}


@scenario("S091.feature", "A TGV by its number")
def test_a_tgv_by_its_number() -> None:
    pass


@scenario("S091.feature", "Live trains off")
def test_live_trains_off() -> None:
    pass


@given("a new train with number 8905, on 23 December, from Paris Montparnasse")
def new_tgv(world: dict[str, Any]) -> None:
    w = World(world["folder"])
    w.type(
        number="TGV 8905",
        departure_date="2026-12-23",
        departure_name="Paris Montparnasse",
        departure_latitude="48.8393",
        departure_longitude="2.3183",
    )
    world["w"] = w


@given('the "Live trains from Transitous" source is off')
def off(world: dict[str, Any]) -> None:
    w = World(world["folder"], on=False)
    w.type(number="TGV 8905", departure_date="2026-12-23", departure_name="Paris Montparnasse")
    world["w"] = w


@when('the user chooses "Look Up"')
def look_up(world: dict[str, Any]) -> None:
    world["w"].look_up()


@then("the departure is 17:34, and Saint-Nazaire at 20:34 is offered as the arrival")
def filled(world: dict[str, Any]) -> None:
    w: World = world["w"]
    assert w.value("departure_time") == "17:34"
    assert w.value("departure_platform") == "6"
    assert w.page.dialog is w.editor  # the stops are in the editor, not above it
    offers = tagged(w.editor, "offers", True)
    assert offers.visible
    shown = texts(offers)
    assert "Where do you get off?" in shown
    assert "Saint-Nazaire" in shown and any(t.startswith("20:34") for t in shown)
    tagged(offers, "stop", "Saint-Nazaire").on_click(None)
    assert not offers.visible
    assert w.value("arrival_name") == "Saint-Nazaire"
    assert (w.value("arrival_date"), w.value("arrival_time")) == ("2026-12-23", "20:34")
    assert w.value("arrival_latitude").startswith("47.28")


@then("the editor says live trains are off, and nothing is asked")
def said_off(world: dict[str, Any]) -> None:
    w: World = world["w"]
    assert LOOK_UP_OFF in texts(w.page.dialog)
    assert w.server.calls == []


# --- around the scenarios ---


def test_a_typed_time_is_not_overwritten(tmp_path: Path) -> None:
    w = World(tmp_path)
    w.type(
        number="8905",
        departure_date="2026-12-23",
        departure_name="Paris Montparnasse",
        departure_latitude="48.8393",
        departure_longitude="2.3183",
        departure_time="17:30",
    )
    w.look_up()
    assert w.value("departure_time") == "17:30"


def test_missing_fields_are_asked_for_first(tmp_path: Path) -> None:
    w = World(tmp_path)
    w.type(number="8905")
    w.look_up()
    assert "Type the number, the date and the departure station first" in texts(w.page.dialog)
    assert w.server.calls == []


def test_on_a_phone_the_stops_are_in_the_editor_sheet(tmp_path: Path) -> None:
    w = World(tmp_path, width=380)
    assert isinstance(w.editor, ft.BottomSheet)
    w.type(
        number="TGV 8905",
        departure_date="2026-12-23",
        departure_name="Paris Montparnasse",
        departure_latitude="48.8393",
        departure_longitude="2.3183",
    )
    w.look_up()
    assert w.page.dialog is w.editor and tagged(w.editor, "offers", True).visible


def test_the_stops_stay_hidden_when_nothing_is_found(tmp_path: Path) -> None:
    w = World(tmp_path)
    w.type(
        number="1234",
        departure_date="2026-12-23",
        departure_name="Paris Montparnasse",
        departure_latitude="48.8393",
        departure_longitude="2.3183",
    )
    w.look_up()
    assert "No 1234 from Paris Montparnasse that day in Transitous" in texts(w.page.dialog)
    assert not tagged(w.editor, "offers", True).visible


def test_the_stops_stay_when_the_window_narrows(tmp_path: Path) -> None:
    w = World(tmp_path)
    w.type(
        number="TGV 8905",
        departure_date="2026-12-23",
        departure_name="Paris Montparnasse",
        departure_latitude="48.8393",
        departure_longitude="2.3183",
    )
    w.look_up()
    w.page.resize(380)
    w.shell.resize(380)
    rebuilt = w.page.dialog
    assert isinstance(rebuilt, ft.BottomSheet)
    offers = tagged(rebuilt, "offers", True)
    assert offers.visible and "Saint-Nazaire" in texts(offers)
