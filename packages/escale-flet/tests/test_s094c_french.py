"""S094c — Escale in French when the system is in French."""

from __future__ import annotations

import asyncio
from collections.abc import Iterator
from datetime import datetime
from types import SimpleNamespace
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenarios, then, when

from escale_core import i18n
from escale_core.extraction import Document
from escale_core.importer import reservation_from_jsonld
from escale_core.store import InMemoryReservationStore
from escale_flet.app import system_language
from escale_flet.demo import LONDON_TRIP
from escale_flet.shell import Shell
from escale_flet.testing import FakePage, texts

scenarios("S094c.feature")


class Device(FakePage):
    """A page whose device reports ``locales``, as Flet's ``get_device_info`` does."""

    def __init__(self, *locales: ft.Locale) -> None:
        super().__init__(width=1000)
        self.locales = list(locales)

    async def get_device_info(self) -> Any:
        return SimpleNamespace(locales=self.locales)


@pytest.fixture(autouse=True)
def english_after() -> Iterator[None]:
    yield
    i18n.use(None)


def opens(page: Device) -> Shell:
    i18n.use(asyncio.run(system_language(cast(ft.Page, page), env={})))
    store = InMemoryReservationStore()
    found = [r for r in (reservation_from_jsonld(e, ("d",)) for e in LONDON_TRIP) if r]
    asyncio.run(store.add(Document("d", "b.pdf", "application/pdf"), found))
    now = datetime.fromisoformat(LONDON_TRIP[0]["reservationFor"]["departureTime"])
    shell = Shell(store=store, clock=lambda: now.replace(hour=6))
    shell.mount(cast(ft.Page, page))
    asyncio.run(shell.refresh())
    return shell


@given("a system in French", target_fixture="page")
def french() -> Device:
    return Device(ft.Locale("fr", "FR"), ft.Locale("en", "GB"))


@given("a system in a language with no catalogue", target_fixture="page")
def untranslated() -> Device:
    return Device(ft.Locale("tlh"))


@when("Escale opens on a trip", target_fixture="shell")
@when("Escale opens", target_fixture="shell")
def escale_opens(page: Device) -> Shell:
    return opens(page)


def tabs(shell: Shell) -> list[str]:
    return [s.label.value for s in shell.switcher.segments if isinstance(s.label, ft.Text)]


FRENCH = (
    'the tabs read "En cours", "Mes voyages", "Statistiques", and a train\'s day reads '
    '"mer. 8 juil."'
)


@then(FRENCH)
def in_french(page: Device, shell: Shell) -> None:
    assert tabs(shell) == ["En cours", "Mes voyages", "Statistiques"]
    assert any("mer. 8 juil." in t for t in texts(page.controls))


@then("it is in English")
def in_english(shell: Shell) -> None:
    assert tabs(shell) == ["Current", "My trips", "Statistics"]


# --- around the scenarios ---


def test_the_environment_when_the_device_says_nothing() -> None:
    page = FakePage(width=1000)
    env = {"LANGUAGE": "fr_BE:en", "LANG": "C.UTF-8"}
    assert asyncio.run(system_language(cast(ft.Page, page), env=env)) == "fr"
    assert asyncio.run(system_language(cast(ft.Page, page), env={"LANG": "C.UTF-8"})) is None


def test_the_language_changes_while_escale_is_open() -> None:
    page = Device(ft.Locale("en", "GB"))
    shell = opens(page)
    assert tabs(shell)[0] == "Current"
    i18n.use(i18n.pick(["fr_FR"]))
    shell.retranslate()
    assert tabs(shell)[0] == "En cours"


def test_every_text_has_its_french_translation() -> None:
    from babel.messages.pofile import read_po

    with (i18n.LOCALES / "fr" / "LC_MESSAGES" / "escale.po").open("rb") as f:
        catalogue = read_po(f)
    untranslated = [
        m.id
        for m in catalogue
        if m.id and (not m.string or (isinstance(m.string, tuple) and not all(m.string)))
    ]
    assert untranslated == []
