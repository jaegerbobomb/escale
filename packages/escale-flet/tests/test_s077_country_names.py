"""S077 — Country names in addresses."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core.countries import country_name
from escale_core.extraction import Document
from escale_core.importer import reservation_from_jsonld
from escale_core.maps import place_address
from escale_core.osm import Candidate
from escale_core.store import InMemoryReservationStore
from escale_flet.place_search import candidates_dialog
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, texts

scenarios("S077.feature")

CHECK_IN = datetime.fromisoformat("2027-07-08T15:00:00+01:00")


class World:
    def __init__(self) -> None:
        self.page = FakePage(width=1000)
        self.store = InMemoryReservationStore()
        self.shown: list[str] = []
        self.place: dict[str, Any] = {}


@pytest.fixture
def world() -> World:
    return World()


@given('a stay at "1 Test Street, London" in the country "GB"')
def london_stay(world: World) -> None:
    element = {
        "@type": "LodgingReservation",
        "checkinTime": CHECK_IN.isoformat(),
        "checkoutTime": (CHECK_IN + timedelta(days=2)).isoformat(),
        "reservationFor": {
            "@type": "LodgingBusiness",
            "name": "Hotel Test",
            "address": {
                "@type": "PostalAddress",
                "streetAddress": "1 Test Street",
                "addressLocality": "London",
                "addressCountry": "GB",
            },
        },
    }
    r = reservation_from_jsonld(element, ("d",))
    assert r is not None
    asyncio.run(world.store.add(Document("d", "h.pdf", "application/pdf"), [r]))


@when("the user opens its detail")
def open_detail(world: World) -> None:
    shell = Shell(store=world.store, clock=lambda: CHECK_IN - timedelta(hours=3))
    shell.mount(cast(ft.Page, world.page))
    asyncio.run(shell.refresh())
    assert shell.trip is not None
    shell.open_detail(shell.trip.reservations[0])
    world.shown = texts(shell.body)


@then('its address ends with "United Kingdom"')
def ends_with_name(world: World) -> None:
    assert any(t.endswith("London, United Kingdom") for t in world.shown), world.shown


@given('OpenStreetMap finds "Réserve naturelle de Bandia" in Bandia, country "SN"')
def bandia(world: World) -> None:
    world.place = {
        "found": Candidate(
            name="Réserve naturelle de Bandia", kind="Nature reserve", city="Bandia", country="SN"
        )
    }


@when("the candidates are shown")
def candidates(world: World) -> None:
    found = world.place["found"]
    world.shown = texts(candidates_dialog([found], "“Bandia”", lambda c: None, lambda _: None))


@then('the reserve\'s line says "Nature reserve · Bandia, Senegal"')
def candidate_line(world: World) -> None:
    assert "Nature reserve · Bandia, Senegal" in world.shown


@given('a place in the country "XZ"')
def unknown(world: World) -> None:
    world.place = {"address": {"addressLocality": "Nowhere", "addressCountry": "XZ"}}


@when("its address is shown")
def address_shown(world: World) -> None:
    world.shown = [place_address(world.place) or ""]


@then('it ends with "XZ"')
def ends_with_code(world: World) -> None:
    assert world.shown == ["Nowhere, XZ"]


def test_a_name_is_kept_and_a_code_named() -> None:
    assert country_name("sn") == "Senegal"
    assert country_name("Sénégal") == "Sénégal"
    assert country_name("") == ""
