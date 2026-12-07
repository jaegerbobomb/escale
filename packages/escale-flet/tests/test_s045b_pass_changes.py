"""S045b — what a newer pass changed, shown on the booking until its detail is seen."""

from __future__ import annotations

import asyncio
import json
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core.extraction import ExtractedReservation
from escale_core.importer import Importer
from escale_core.pass_changes import Changed, PassChanges, changes
from escale_core.store import InMemoryReservationStore
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, texts

scenarios("S045b.feature")

NOW = datetime.fromisoformat("2027-03-12T04:00:00+00:00")
UPDATED = datetime.fromisoformat("2027-03-12T05:12:00+00:00")


def boarding_pass(folder: Path, gate: str, departure: str = "07:15") -> Path:
    content = {
        "formatVersion": 1,
        "passTypeIdentifier": "pass.com.example.air",
        "serialNumber": "AB123",
        "organizationName": "Example Air",
        "boardingPass": {
            "auxiliaryFields": [
                {"key": "gate", "value": gate},
                {"key": "departure", "value": departure},
            ]
        },
    }
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "boarding.pkpass"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("pass.json", json.dumps(content))
    return path


class Extractor:
    async def extract(self, path: Path) -> list[dict[str, Any]]:
        with zipfile.ZipFile(path) as z:
            found = json.loads(z.read("pass.json"))["boardingPass"]["auxiliaryFields"]
        fields = {f["key"]: f["value"] for f in found}
        return [
            {
                "@type": "FlightReservation",
                "reservationNumber": "XYZ789",
                "underName": {"@type": "Person", "name": "Jane Doe"},
                "reservationFor": {
                    "@type": "Flight",
                    "flightNumber": "EA 12",
                    "departureGate": fields["gate"],
                    "departureTime": f"2027-03-12T{fields['departure']}:00+01:00",
                    "arrivalTime": "2027-03-12T12:00:00+00:00",
                    "departureAirport": {"@type": "Airport", "iataCode": "CDG"},
                    "arrivalAirport": {"@type": "Airport", "iataCode": "DSS"},
                },
            }
        ]


class World:
    def __init__(self, tmp: Path) -> None:
        self.tmp = tmp
        self.store = InMemoryReservationStore()
        self.importer = Importer(Extractor(), self.store)
        self.changes = PassChanges(tmp / "pass-changes.json", lambda: UPDATED)
        self.page = FakePage(width=1000)
        self.shell = Shell(
            importer=self.importer,
            store=self.store,
            clock=lambda: NOW,
            pass_changes=self.changes,
        )
        self.shell.mount(cast(ft.Page, self.page))
        self.versions = 0

    def imports(self, gate: str, departure: str = "07:15") -> None:
        self.versions += 1
        path = boarding_pass(self.tmp / f"v{self.versions}", gate, departure)
        asyncio.run(self.importer.confirm(asyncio.run(self.importer.preview(path))))
        asyncio.run(self.shell.refresh())

    def booking(self) -> ExtractedReservation:
        [r] = asyncio.run(self.store.reservations())
        return r

    def marks(self) -> list[str]:
        timeline = self.shell._timeline
        return [t for c in _all(timeline, "pass_changed") for t in texts(c)]


def _all(control: Any, key: str) -> list[Any]:
    from escale_flet.testing import walk

    return [c for c in walk(control) if isinstance(c.data, dict) and key in c.data]


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


@given('a boarding pass with gate "K32"')
def gate_k32(world: World) -> None:
    world.imports("K32")


@when('a newer version with gate "K40" updates it')
def gate_k40(world: World) -> None:
    world.imports("K40")


@then('the flight card shows the gate "K32 → K40"')
def card_shows(world: World) -> None:
    assert world.marks() == ["Gate K32 → K40"]


@then('the detail says "Updated by" the issuer with the time of the update')
def detail_says(world: World) -> None:
    world.shell.open_detail(world.booking())
    shown = texts(world.shell.body)
    assert "Gate K32 → K40" in shown
    assert "Updated by Example Air" in shown
    assert any(t.endswith("· " + f"{UPDATED.astimezone():%H:%M}") for t in shown)


@given('a flight card showing "K32 → K40"')
def card_with_mark(world: World) -> None:
    world.imports("K32")
    world.imports("K40")
    assert world.marks() == ["Gate K32 → K40"]


@when("the user opens its detail and goes back")
def opens_and_back(world: World) -> None:
    world.shell.open_detail(world.booking())
    asyncio.run(world.shell.close_detail())


@then('the card shows the gate "K40" without a mark')
def no_mark(world: World) -> None:
    assert world.marks() == []
    assert world.booking().raw["reservationFor"]["departureGate"] == "K40"


# --- details ---


def test_only_moved_fields_are_marked() -> None:
    old = {"reservationFor": {"departureGate": "K32", "departureTime": "2027-03-12T07:15:00+01:00"}}
    new = {
        "reservationFor": {
            "departureGate": "K32",
            "departureTime": "2027-03-12T07:45:00+01:00",
            "departureTerminal": "2E",  # appears: not a move
        }
    }
    assert changes(old, new) == (Changed("Departure", "07:15", "07:45"),)


def test_a_second_update_keeps_the_first_old_value(world: World) -> None:
    world.imports("K32")
    world.imports("K40")
    world.imports("K45", departure="07:45")
    assert world.marks() == ["Gate K32 → K45", "Departure 07:15 → 07:45"]


def test_a_value_back_to_what_it_was_is_no_longer_marked(world: World) -> None:
    world.imports("K32")
    world.imports("K40")
    world.imports("K32")
    assert world.marks() == []


def test_the_marks_survive_a_restart(world: World) -> None:
    world.imports("K32")
    world.imports("K40")
    again = PassChanges(world.tmp / "pass-changes.json", lambda: NOW)
    found = again.of(world.booking())
    assert found is not None
    assert found.issuer == "Example Air" and found.at == UPDATED
    assert [c.text() for c in found.changes] == ["Gate K32 → K40"]
