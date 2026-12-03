"""S023a — Complete a stay from OpenStreetMap."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core.extraction import Document
from escale_core.importer import reservation_from_jsonld
from escale_core.osm import Candidate
from escale_core.settings import NetworkSources, SettingsFile
from escale_core.sources import OSM_PLACES
from escale_core.store import InMemoryReservationStore
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, action, button, click, tagged, texts, walk

scenarios("S023a.feature")

CHECK_IN = datetime.fromisoformat("2027-07-08T15:00:00+02:00")
FOUND = [
    Candidate(
        name="Hôtel du Nord",
        kind="Hotel",
        street="102 Quai de Jemmapes",
        postal_code="75010",
        city="Paris",
        country="FR",
        latitude="48.8721",
        longitude="2.3651",
        telephone="+33 1 40 40 78 78",
        osm_url="https://www.openstreetmap.org/node/123456",
    ),
    Candidate(name="Hôtel du Nord annexe", kind="Guest house", city="Paris"),
]


class FakePlaces:
    def __init__(self, found: list[Candidate] | None = None, down: bool = False) -> None:
        self.asked: list[tuple[str, str]] = []
        self.found = FOUND if found is None else found
        self.down = down

    async def search(self, name: str, town: str) -> list[Candidate]:
        self.asked.append((name, town))
        if self.down:
            raise OSError("unreachable")
        return self.found

    async def find(self, name: str, town: str) -> list[Candidate]:
        return []

    async def nearby(self, place: str, radius: int) -> list[Candidate]:
        return []


class World:
    def __init__(self, folder: Path) -> None:
        self.page = FakePage(width=1000)
        self.store = InMemoryReservationStore()
        self.sources = NetworkSources(SettingsFile(folder / "settings.json"))
        self.places = FakePlaces()
        self.toasts: list[str] = []

    def stay(self, **place: Any) -> None:
        element = {
            "@type": "LodgingReservation",
            "reservationNumber": "H1",
            "checkinTime": CHECK_IN.isoformat(),
            "checkoutTime": (CHECK_IN + timedelta(days=2)).isoformat(),
            "reservationFor": {
                "@type": "LodgingBusiness",
                "name": "Hôtel du Nord",
                "address": {"@type": "PostalAddress", "addressLocality": "Paris"},
                **place,
            },
        }
        r = reservation_from_jsonld(element, ("d",))
        assert r is not None
        asyncio.run(self.store.add(Document("d", "h.pdf", "application/pdf"), [r]))

    def open(self) -> None:
        self.shell = Shell(
            store=self.store,
            clock=lambda: CHECK_IN - timedelta(hours=3),
            sources=self.sources,
            places=self.places,
        )
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())
        assert self.shell.trip is not None
        self.shell.open_detail(self.shell.trip.reservations[0])

    def complete(self) -> None:
        asyncio.run(action(self.shell.body, "Complete from OpenStreetMap").on_click(None))

    def pick(self, index: int) -> None:
        asyncio.run(tagged(self.page.dialog, "candidate", index).on_click(None))

    def saved(self) -> dict[str, Any]:
        [stay] = asyncio.run(self.store.reservations())
        place = stay.raw["reservationFor"]
        assert isinstance(place, dict)
        return place


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


@given('the source "Places from OpenStreetMap" is enabled')
def enabled(world: World) -> None:
    world.sources.set(OSM_PLACES, True)


@given('the source "Places from OpenStreetMap" is disabled')
def disabled(world: World) -> None:
    assert not world.sources.enabled(OSM_PLACES)


@given('a stay "Hôtel du Nord" in Paris without address nor coordinates')
def bare(world: World) -> None:
    world.stay()


@given('a stay "Hôtel du Nord" in Paris whose telephone was typed by the user')
def typed_phone(world: World) -> None:
    world.stay(telephone="+33 6 00 00 00 00")


@when('the user chooses "Complete from OpenStreetMap" and picks the first candidate')
def complete_first(world: World) -> None:
    world.open()
    world.complete()
    world.pick(0)


@when("the user completes it from a candidate with another telephone")
def complete_other_phone(world: World) -> None:
    complete_first(world)


@when("the user opens a stay without address")
def open_bare(world: World) -> None:
    world.stay()
    world.open()


@then("the stay has the candidate's address and coordinates")
def has_address(world: World) -> None:
    place = world.saved()
    assert place["address"]["streetAddress"] == "102 Quai de Jemmapes"
    assert place["geo"]["latitude"] == 48.8721
    assert world.page.dialog is None
    assert "102 Quai de Jemmapes" in " ".join(texts(world.shell.body))


@then("its name is unchanged")
def same_name(world: World) -> None:
    assert world.saved()["name"] == "Hôtel du Nord"


@then("the stay keeps the telephone typed by the user")
def kept_phone(world: World) -> None:
    assert world.saved()["telephone"] == "+33 6 00 00 00 00"


@then('no "Complete from OpenStreetMap" action is shown')
def no_action(world: World) -> None:
    assert "Complete from OpenStreetMap" not in texts(world.shell.body)


@then("no network request is made")
def no_request(world: World) -> None:
    assert world.places.asked == []


# --- details ---


def test_the_candidates_name_their_kind_and_osm(world: World) -> None:
    enabled(world)
    bare(world)
    world.open()
    world.complete()
    shown = texts(world.page.dialog)
    assert world.places.asked == [("Hôtel du Nord", "Paris")]
    assert "Hôtel du Nord annexe" in shown
    assert any("Hotel · 102 Quai de Jemmapes, Paris" in t for t in shown)
    assert "© OpenStreetMap contributors" in shown


def test_cancelling_the_candidates_changes_nothing(world: World) -> None:
    enabled(world)
    bare(world)
    world.open()
    world.complete()
    click(button(world.page.dialog, "Cancel"))
    assert world.page.dialog is None
    assert "geo" not in world.saved()


def test_nothing_found_says_so(world: World) -> None:
    enabled(world)
    bare(world)
    world.places.found = []
    world.open()
    world.complete()
    assert any("Nothing found" in t for t in texts(world.page.dialog))


def test_an_unreachable_service_says_so(world: World) -> None:
    enabled(world)
    bare(world)
    world.places.down = True
    world.open()
    world.complete()
    assert isinstance(world.page.dialog, ft.SnackBar)
    assert "OpenStreetMap could not be reached." in texts(world.page.dialog)


def test_a_complete_stay_offers_nothing(world: World) -> None:
    enabled(world)
    world.stay(
        address={"@type": "PostalAddress", "streetAddress": "1 rue X", "addressLocality": "Paris"},
        geo={"latitude": 48.8, "longitude": 2.3},
        telephone="+33 1",
    )
    world.open()
    assert "Complete from OpenStreetMap" not in texts(world.shell.body)


def test_the_preferences_switch_the_source(world: World) -> None:
    from escale_core.account import Account
    from escale_core.adapters.fake_nextcloud import FakeNextcloud
    from escale_core.passwords import MemoryPasswords

    settings = SettingsFile(world.sources._settings.path)
    account = Account(settings, MemoryPasswords(), lambda *_: FakeNextcloud([]))
    shell = Shell(store=world.store, account=account, sources=world.sources)
    shell.mount(cast(ft.Page, world.page))
    asyncio.run(shell.open_preferences())
    switch: Any = next(
        c for c in walk(world.page.dialog) if isinstance(c, ft.Switch) and c.data == OSM_PLACES
    )
    assert switch.value is False
    assert "nominatim.openstreetmap.org" in " ".join(texts(world.page.dialog))
    switch.value = True
    switch.on_change(None)
    assert world.sources.enabled(OSM_PLACES)


def test_the_candidates_follow_the_window_across_450_px(world: World) -> None:
    enabled(world)
    bare(world)
    world.open()
    world.complete()
    assert isinstance(world.page.dialog, ft.AlertDialog)
    world.page.width = 380
    world.shell.resize(380)
    assert isinstance(world.page.dialog, ft.BottomSheet)
    assert len(world.page.dialogs) == 1
    world.pick(0)
    assert world.saved()["address"]["streetAddress"] == "102 Quai de Jemmapes"


def test_dismissing_the_candidates_forgets_them(world: World) -> None:
    enabled(world)
    bare(world)
    world.open()
    world.complete()
    dialog: Any = world.page.dialog
    world.page.pop_dialog()
    dialog.on_dismiss(None)
    world.page.width = 380
    world.shell.resize(380)
    assert world.page.dialog is None
