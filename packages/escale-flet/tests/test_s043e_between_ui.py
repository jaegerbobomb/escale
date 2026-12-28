"""S043e — a transfer card between two places of a trip."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core.connections import Gated, Journey, Query, Ride, Stop
from escale_core.extraction import Document
from escale_core.importer import reservation_from_jsonld
from escale_core.settings import NetworkSources, SettingsFile
from escale_core.sources import TRANSIT_LIVE
from escale_core.store import InMemoryReservationStore
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, tagged, texts, walk

scenarios("S043e.feature")


def geo(lat: float, lon: float) -> dict[str, Any]:
    return {"@type": "GeoCoordinates", "latitude": lat, "longitude": lon}


NORD = {"@type": "TrainStation", "name": "Paris Gare du Nord", "geo": geo(48.8809, 2.3553)}
PANCRAS = {"@type": "TrainStation", "name": "London St Pancras", "geo": geo(51.5319, -0.1263)}
ELEMENTS: list[dict[str, Any]] = [
    {
        "@type": "TrainReservation",
        "reservationNumber": "9014",
        "reservationFor": {
            "@type": "TrainTrip",
            "trainNumber": "9014",
            "departureStation": NORD,
            "arrivalStation": PANCRAS,
            "departureTime": "2026-07-08T08:01:00+02:00",
            "arrivalTime": "2026-07-08T09:30:00+01:00",
        },
    },
    {
        "@type": "LodgingReservation",
        "reservationNumber": "H1",
        "reservationFor": {
            "@type": "LodgingBusiness",
            "name": "The Hoxton, Holborn",
            "geo": geo(51.5174, -0.1137),
        },
        "checkinTime": "2026-07-08T15:00:00+01:00",
        "checkoutTime": "2026-07-10T11:00:00+01:00",
    },
]


class Planner:
    def __init__(self) -> None:
        self.queries: list[Query] = []

    async def plan(self, query: Query) -> list[Journey]:
        self.queries.append(query)
        leave = query.after + timedelta(minutes=6)
        middle, arrive = leave + timedelta(minutes=3), leave + timedelta(minutes=14)
        return [
            Journey(
                (
                    Ride("walk", "", Stop("START", leave), Stop("King's Cross", middle)),
                    Ride("local", "Piccadilly", Stop("K", middle), Stop("H", arrive), kind="metro"),
                )
            )
        ]


def world(tmp: Path, live: bool) -> tuple[Shell, Planner]:
    settings = SettingsFile(tmp / "settings.json")
    sources = NetworkSources(settings)
    sources.set(TRANSIT_LIVE, live)
    planner = Planner()
    store = InMemoryReservationStore()
    found = [r for r in (reservation_from_jsonld(e, ("d",)) for e in ELEMENTS) if r]
    asyncio.run(store.add(Document("d", "t.pdf", "application/pdf"), found))
    shell = Shell(
        store=store,
        clock=lambda: datetime.fromisoformat("2026-07-08T06:00:00+02:00"),
        options=settings,
        sources=sources,
        planner=Gated(planner, lambda: sources.enabled(TRANSIT_LIVE)),
    )
    shell.mount(cast(ft.Page, FakePage(width=1000)))
    asyncio.run(shell.refresh())
    return shell, planner


@pytest.fixture
def ctx(tmp_path: Path) -> dict[str, Any]:
    return {"tmp": tmp_path}


@given(
    "a train arriving at London St Pancras at 09:30 and a stay at The Hoxton, Holborn the same day"
)
def trip(ctx: dict[str, Any]) -> None:
    pass  # ELEMENTS


@when('the trip is shown with "Live trains from Transitous" on')
def shown(ctx: dict[str, Any]) -> None:
    ctx["shell"], ctx["planner"] = world(ctx["tmp"], live=True)


@then("a transfer card between them says how to get from the station to the hotel")
def between(ctx: dict[str, Any]) -> None:
    shell: Shell = ctx["shell"]
    card = tagged(shell.body, "transfer", "between")
    said = texts(card)
    assert "London St Pancras → The Hoxton, Holborn" in said
    assert any(t.startswith("Leave at 09:36") for t in said)
    assert "Walk 3 min · Piccadilly" in said
    blocks = list(walk(shell.body))
    segments = [c for c in blocks if isinstance(c.data, dict) and "segment" in c.data]
    train, hotel = segments[0], segments[1]
    assert blocks.index(train) < blocks.index(card) < blocks.index(hotel)
    [query] = ctx["planner"].queries
    assert not query.arrive_by


def test_no_home_place_needed_and_nothing_asked_while_off(tmp_path: Path) -> None:
    shell, planner = world(tmp_path, live=False)
    card = tagged(shell.body, "transfer", "between")
    assert planner.queries == []
    assert not any(t.startswith("Leave at") for t in texts(card))
