"""S102 — the editor says whether the country typed is one Escale knows."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from escale_core import i18n
from escale_core.importer import reservation_from_jsonld
from escale_core.stays import StayFields
from escale_flet.editor import country_helper
from escale_flet.stay_editor import stay_editor
from escale_flet.testing import click, tagged, walk

scenarios("S102.feature")


@pytest.fixture(autouse=True)
def english_after() -> Iterator[None]:
    yield
    i18n.use(None)


@pytest.fixture
def world() -> dict[str, Any]:
    return {}


def _stay() -> Any:
    r = reservation_from_jsonld(
        {
            "@type": "LodgingReservation",
            "reservationNumber": "H1",
            "reservationFor": {"@type": "LodgingBusiness", "name": "Hotel Example"},
            "checkinTime": "2026-12-10T15:00:00+01:00",
            "checkoutTime": "2026-12-12T11:00:00+01:00",
        },
        (),
    )
    assert r is not None
    return r


def _field(world: dict[str, Any]) -> Any:
    return tagged(world["editor"], "field", "country")


@given("Escale in English and a stay being edited")
@given("a stay being edited")
def editing(world: dict[str, Any]) -> None:
    i18n.use(None)
    saved: list[StayFields] = []

    async def on_save(fields: StayFields) -> None:
        saved.append(fields)

    world["saved"] = saved
    world["editor"] = stay_editor(_stay(), on_save, lambda _: None, lambda _: None)


@when(parsers.parse('the user types "{text}" in its country field'))
def types(world: dict[str, Any], text: str) -> None:
    f = _field(world)
    f.value = text
    f.on_change(None)


def _saved(world: dict[str, Any]) -> StayFields:
    [button] = [c for c in walk(world["editor"]) if isinstance(c, ft.FilledButton)]
    click(button)
    return cast(StayFields, world["saved"][-1])


@then(parsers.parse('the field says "{name}" is kept, and saving keeps "{code}"'))
def known(world: dict[str, Any], name: str, code: str) -> None:
    f = _field(world)
    assert f.helper is not None and f.helper.endswith(name)
    assert f.error is None
    assert _saved(world).country == code


@then(
    parsers.parse(
        "the field says it is not a country Escale knows and is kept as typed, "
        'and saving keeps "{text}"'
    )
)
def unknown(world: dict[str, Any], text: str) -> None:
    f = _field(world)
    assert f.error == "Not a country Escale knows: kept as typed"
    assert _saved(world).country == text


def test_nothing_while_empty_or_a_name_begun() -> None:
    assert country_helper("") == (None, None)
    assert country_helper("Se") == (None, None)  # two lowercase letters: a name begun


def test_a_code_shows_its_country_s_name() -> None:
    i18n.use("fr")
    assert country_helper("SN") == ("Reconnu : Sénégal", None)


def test_a_picked_suggestion_says_its_country(world: dict[str, Any]) -> None:
    editing(world)
    types(world, "Sén")
    assert (_field(world).helper, _field(world).error) == (None, None)  # still typing
    click(tagged(world["editor"], "country", "SN"))
    assert _field(world).helper == "Recognised: Senegal"
    assert _field(world).error is None
