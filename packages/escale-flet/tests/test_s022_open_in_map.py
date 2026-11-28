"""S022 — Open a place in a map app."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from escale_core.extraction import Document
from escale_core.importer import reservation_from_jsonld
from escale_core.store import InMemoryReservationStore
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, action, texts

scenarios("S022.feature")

CHECK_IN = datetime.fromisoformat("2027-07-08T15:00:00+02:00")


def stay(**place: Any) -> dict[str, Any]:
    return {
        "@type": "LodgingReservation",
        "reservationNumber": "H1",
        "checkinTime": CHECK_IN.isoformat(),
        "checkoutTime": (CHECK_IN + timedelta(days=2)).isoformat(),
        "reservationFor": {"@type": "LodgingBusiness", "name": "Hôtel du Nord", **place},
    }


class World:
    def __init__(self) -> None:
        self.page = FakePage(width=1000)
        self.launched: list[str] = []
        self.handled = {"geo"}
        """URI schemes the system has an app for."""

    async def launch(self, url: str) -> None:
        self.launched.append(url)

    async def can_launch(self, url: str) -> bool:
        return url.split(":", 1)[0] in self.handled

    def show(self, element: dict[str, Any]) -> None:
        store = InMemoryReservationStore()
        r = reservation_from_jsonld(element, ("d",))
        assert r is not None
        asyncio.run(store.add(Document("d", "h.pdf", "application/pdf"), [r]))
        self.shell = Shell(
            store=store,
            clock=lambda: CHECK_IN - timedelta(hours=3),
            launch=self.launch,
            can_launch=self.can_launch,
        )
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())
        assert self.shell.trip is not None
        self.shell.open_detail(self.shell.trip.reservations[0])

    def open_in_map(self) -> None:
        row = action(self.shell.body, "Open in a map app")
        asyncio.run(row.on_click(None))


@pytest.fixture
def world() -> World:
    return World()


@given('a stay "Hôtel du Nord" at 48.8721, 2.3651')
def with_coordinates(world: World) -> None:
    world.show(stay(geo={"@type": "GeoCoordinates", "latitude": 48.8721, "longitude": 2.3651}))


@given('a stay "Hôtel du Nord" at "102 Quai de Jemmapes, 75010 Paris" without coordinates')
def with_address(world: World) -> None:
    world.show(
        stay(
            address={
                "@type": "PostalAddress",
                "streetAddress": "102 Quai de Jemmapes",
                "postalCode": "75010",
                "addressLocality": "Paris",
            }
        )
    )


@given("a stay with a name only")
def name_only(world: World) -> None:
    world.show(stay())


@when('the user chooses "Open in a map app"')
def choose(world: World) -> None:
    world.open_in_map()


@then(parsers.parse("the system is asked to open `{uri}`"))
def asked(world: World, uri: str) -> None:
    assert world.launched == [uri]


@then("the system is asked to open a `geo:0,0?q=` URI with that address")
def asked_address(world: World) -> None:
    assert world.launched == ["geo:0,0?q=102%20Quai%20de%20Jemmapes%2C%2075010%20Paris"]


@then('no "Open in a map app" action is shown')
def no_action(world: World) -> None:
    assert "Open in a map app" not in texts(world.shell.body)


# --- details ---


def test_no_map_app_opens_openstreetmap(world: World) -> None:
    world.handled = {"https"}
    with_coordinates(world)
    world.open_in_map()
    assert world.launched == [
        "https://www.openstreetmap.org/?mlat=48.8721&mlon=2.3651#map=17/48.8721/2.3651"
    ]
