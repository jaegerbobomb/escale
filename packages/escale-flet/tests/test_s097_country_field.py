"""S097 — a country picked by its name in the user's language, kept as its ISO code."""

from __future__ import annotations

import asyncio
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from escale_core import i18n
from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.countries import country_name
from escale_core.importer import reservation_from_jsonld
from escale_core.passwords import MemoryPasswords
from escale_core.settings import SettingsFile
from escale_core.stays import StayFields
from escale_core.store import InMemoryReservationStore
from escale_core.trips import group
from escale_flet.shell import Shell
from escale_flet.stay_editor import stay_editor
from escale_flet.testing import FakePage, click, tagged, texts, walk
from escale_flet.timeline import trip_view

scenarios("S097.feature")


@pytest.fixture(autouse=True)
def english_after() -> Iterator[None]:
    yield
    i18n.use(None)


@pytest.fixture
def world() -> dict[str, Any]:
    return {}


def stay(country: str, town: str = "Dakar", day: int = 10) -> Any:
    r = reservation_from_jsonld(
        {
            "@type": "LodgingReservation",
            "reservationNumber": f"H{day}",
            "reservationFor": {
                "@type": "LodgingBusiness",
                "name": f"Hôtel {town}",
                "address": {
                    "@type": "PostalAddress",
                    "addressLocality": town,
                    "addressCountry": country,
                },
            },
            "checkinTime": f"2026-12-{day:02d}T15:00:00+01:00",
            "checkoutTime": f"2026-12-{day + 2:02d}T11:00:00+01:00",
        },
        (),
    )
    assert r is not None
    return r


def open_editor(world: dict[str, Any], country: str) -> None:
    saved: list[StayFields] = []

    async def on_save(fields: StayFields) -> None:
        saved.append(fields)

    world["saved"] = saved
    world["editor"] = stay_editor(stay(country), on_save, lambda _: None, lambda _: None)


def field(world: dict[str, Any]) -> Any:
    return tagged(world["editor"], "field", "country")


def save(world: dict[str, Any]) -> StayFields:
    [button] = [c for c in walk(world["editor"]) if isinstance(c, ft.FilledButton)]
    click(button)
    return cast(StayFields, world["saved"][-1])


@given("Escale in French and a stay's editor open")
def french_editor(world: dict[str, Any]) -> None:
    i18n.use("fr")
    open_editor(world, "")


@when(parsers.parse('the user types "{letters}" in the country field and picks "{name}"'))
def type_and_pick(world: dict[str, Any], letters: str, name: str) -> None:
    f = field(world)
    f.value = letters
    f.on_change(None)
    click(tagged(world["editor"], "country", next(c for c, n in _offered(world) if n == name)))


def _offered(world: dict[str, Any]) -> list[tuple[str, str]]:
    chips = [c for c in walk(world["editor"]) if isinstance(c.data, dict) and "country" in c.data]
    return [(c.data["country"], texts(c)[0]) for c in chips if c.visible is not False]


@then(parsers.parse('the stay is saved with the country "{code}", and its address reads "{name}"'))
def saved_as_code(world: dict[str, Any], code: str, name: str) -> None:
    assert field(world).value == name
    assert save(world).country == code
    assert country_name(code) == name


@given("Escale in French and a trip from France to Senegal")
def french_trip(world: dict[str, Any]) -> None:
    i18n.use("fr")
    [world["trip"]] = group([stay("FR", "Paris", 10), stay("SN", "Dakar", 12)])


@when("the timeline shows the border")
def border(world: dict[str, Any]) -> None:
    world["view"] = trip_view(world["trip"], datetime.fromisoformat("2026-12-09T12:00:00+01:00"))


@then(parsers.parse('the card reads "{title}"'))
def card_reads(world: dict[str, Any], title: str) -> None:
    assert title in texts(world["view"])


@given(parsers.parse('a stay whose country was saved as "{value}"'))
def saved_as(world: dict[str, Any], value: str) -> None:
    world["value"] = value


@when("its editor opens")
def opens(world: dict[str, Any]) -> None:
    open_editor(world, world["value"])


@then(parsers.parse('the country field still reads "{value}", and saving keeps it'))
def kept(world: dict[str, Any], value: str) -> None:
    assert field(world).value == value
    assert save(world).country == value


def test_a_code_opens_as_the_country_s_name() -> None:
    i18n.use("fr")
    world: dict[str, Any] = {}
    open_editor(world, "GB")
    assert field(world).value == "Royaume-Uni"
    assert save(world).country == "GB"


def test_a_name_typed_whole_is_saved_as_its_code() -> None:
    i18n.use("fr")
    world: dict[str, Any] = {}
    open_editor(world, "")
    f = field(world)
    f.value = "senegal"
    f.on_change(None)
    assert save(world).country == "SN"


def test_no_suggestion_once_the_name_is_whole() -> None:
    i18n.use("fr")
    world: dict[str, Any] = {}
    open_editor(world, "SN")
    assert _offered(world) == []
    f = field(world)
    f.value = "Sén"
    f.on_change(None)
    assert ("SN", "Sénégal") in _offered(world)


def test_an_english_name_stays_what_was_saved_in_english() -> None:
    world: dict[str, Any] = {}
    open_editor(world, "SN")
    assert field(world).value == "Senegal"
    assert save(world).country == "SN"


def test_the_home_country_list_reads_in_the_user_s_language(tmp_path: Path) -> None:
    i18n.use("fr")
    settings = SettingsFile(tmp_path / "settings.json")
    page = FakePage(width=1000)
    account = Account(settings, MemoryPasswords(), lambda *_: FakeNextcloud([]))
    shell = Shell(store=InMemoryReservationStore(), account=account, options=settings)
    shell.mount(cast(ft.Page, page))
    asyncio.run(shell.open_preferences())
    menu = tagged(page.dialog, "home_country")
    names = [o.text for o in menu.options]
    assert ("SN", "Sénégal") in [(o.key, o.text) for o in menu.options]
    assert names.index("Danemark") < names.index("Égypte") < names.index("Espagne")


def test_two_letters_typed_are_not_taken_for_a_code() -> None:
    """ "Se", the start of "Sénégal", is not Sweden's code: the editor rebuilt for
    another width (or saved) keeps "Se" as typed; "SE" in capitals is a code."""
    i18n.use("fr")
    world: dict[str, Any] = {}
    open_editor(world, "")
    f = field(world)
    f.value = "Se"
    f.on_change(None)
    assert save(world).country == "Se"
    f.value = "SE"
    assert save(world).country == "SE"


def test_two_letters_typed_survive_the_editor_rebuilt_for_another_width() -> None:
    i18n.use("fr")
    world: dict[str, Any] = {}
    open_editor(world, "")
    f = field(world)
    f.value = "Se"
    f.on_change(None)
    values = world["editor"].data["values"]()
    rebuilt = stay_editor(stay(""), world["saved"].append, print, print, initial=values)
    assert tagged(rebuilt, "field", "country").value == "Se"
