"""S019 — the sheet of a shared place, and the stay editor it opens."""

from __future__ import annotations

import asyncio
from datetime import datetime
from pathlib import Path
from typing import Any, cast

import flet as ft
from pytest_bdd import given, parsers, scenario, then, when

from escale_core.settings import NetworkSources, SettingsFile
from escale_core.shared_place import GoogleLinks
from escale_core.sources import GOOGLE_LINKS
from escale_core.store import InMemoryReservationStore
from escale_flet.shell import WELCOMED, Shell
from escale_flet.testing import FakePage, button, click, tagged, texts

FEATURE = "S019.feature"


@scenario(FEATURE, "A shared place becomes a pre-filled stay")
def test_a_shared_place_becomes_a_stay() -> None: ...


@scenario(FEATURE, "A short link with the source disabled")
def test_a_short_link_with_the_source_off() -> None: ...


@scenario(FEATURE, "Text that is not a place")
def test_text_that_is_not_a_place() -> None: ...


class World:
    def __init__(self, folder: Path, links_on: bool = False) -> None:
        settings = SettingsFile(folder / "settings.json")
        settings.save_option(WELCOMED, True)
        sources = NetworkSources(settings)
        sources.set(GOOGLE_LINKS, links_on)
        self.asked: list[str] = []

        def locate(url: str, headers: dict[str, str]) -> str | None:
            self.asked.append(url)
            return None

        self.page = FakePage(width=1000)
        self.shell = Shell(
            store=InMemoryReservationStore(),
            clock=lambda: datetime.fromisoformat("2026-12-02T10:00:00+01:00"),
            sources=sources,
            options=settings,
            google_links=GoogleLinks(locate, allowed=lambda: sources.enabled(GOOGLE_LINKS)),
        )
        self.shell.mount(cast(ft.Page, self.page))
        asyncio.run(self.shell.refresh())
        self.text = ""

    def paste(self) -> None:
        [menu] = [c for c in self.shell.add_button.controls if isinstance(c, ft.PopupMenuButton)]
        [item] = [i for i in menu.items if cast(ft.Text, i.content).value == "From a shared place…"]
        click(item)
        field = tagged(self.page.dialog, "field", "shared_place")
        field.value = self.text
        asyncio.run(button(self.page.dialog, "Continue").on_click(None))


@given(
    parsers.parse('the shared text of a Google Maps place "{name}" at "{address}" with its link'),
    target_fixture="world",
)
def shared(tmp_path: Path, name: str, address: str) -> World:
    world = World(tmp_path)
    world.text = f"{name}\n{address}\nhttps://maps.app.goo.gl/AbCdEf123"
    return world


@given('the network source "Google Maps links" is disabled', target_fixture="world")
def links_off(tmp_path: Path) -> World:
    world = World(tmp_path)
    world.text = "https://maps.app.goo.gl/AbCdEf123?g_st=ac"
    return world


@given(parsers.parse('a shared text "{text}"'), target_fixture="world")
def plain(tmp_path: Path, text: str) -> World:
    world = World(tmp_path)
    world.text = text
    return world


@when("Escale receives it")
@when("Escale receives a `maps.app.goo.gl` link")
def receives(world: World) -> None:
    world.paste()


@when('the user chooses "Add as a stay"')
def add_as_stay(world: World) -> None:
    click(button(world.page.dialog, "Add as a stay"))


@then(parsers.parse('the stay editor shows the name "{name}" and the city "{city}"'))
def editor(world: World, name: str, city: str) -> None:
    assert tagged(world.page.dialog, "field", "name").value == name
    assert tagged(world.page.dialog, "field", "city").value == city


@then("the check-in and check-out are empty")
def no_dates(world: World) -> None:
    for name in ("check_in_date", "check_out_date"):
        assert not tagged(world.page.dialog, "field", name).value


@then("no network request is made")
def no_request(world: World) -> None:
    assert world.asked == []


@then("the sheet explains how to enable the source or share the address as text")
def explains(world: World) -> None:
    said = " ".join(texts(world.page.dialog))
    assert "Google Maps links" in said and "name and address as text" in said


@then('the sheet says no place was recognised and offers "Add manually"')
def nothing(world: World) -> None:
    shown = texts(world.page.dialog)
    assert "No place recognised" in shown and "Add manually" in shown


# --- details ---


def test_with_the_source_on_the_link_is_asked_once(tmp_path: Path) -> None:
    world = World(tmp_path, links_on=True)
    world.text = "https://maps.app.goo.gl/AbCdEf123"
    world.paste()
    assert world.asked == ["https://maps.app.goo.gl/AbCdEf123"]
    assert "No place recognised" in texts(world.page.dialog)  # it redirected nowhere useful


def test_a_place_found_shows_its_card(tmp_path: Any) -> None:
    world = World(tmp_path)
    world.text = "geo:48.8721,2.3651?q=48.8721,2.3651(Hôtel du Nord)"
    world.paste()
    shown = texts(world.page.dialog)
    assert "Place found" in shown and "Hôtel du Nord" in shown and "48.8721, 2.3651" in shown
