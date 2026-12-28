"""S087 — the home country, in Preferences and on the trip's border cards."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any, cast

import flet as ft
import pytest
from pytest_bdd import given, scenario, then

from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.importer import reservation_from_jsonld
from escale_core.passwords import MemoryPasswords
from escale_core.settings import SettingsFile
from escale_core.store import InMemoryReservationStore
from escale_flet.shell import WELCOMED, Shell
from escale_flet.testing import FakePage, tagged, texts, walk


def booking(raw: dict[str, Any]) -> Any:
    r = reservation_from_jsonld(raw, ())
    assert r is not None
    return r


def address(town: str, code: str) -> dict[str, Any]:
    return {"@type": "PostalAddress", "addressLocality": town, "addressCountry": code}


def london_stay() -> Any:
    return booking(
        {
            "@type": "LodgingReservation",
            "reservationNumber": "H1",
            "checkinTime": "2026-07-08T15:00:00+01:00",
            "checkoutTime": "2026-07-10T11:00:00+01:00",
            "reservationFor": {
                "@type": "LodgingBusiness",
                "name": "Old Town Rooms",
                "address": address("London", "GB"),
            },
        }
    )


def geneva_to_milan() -> Any:
    return booking(
        {
            "@type": "TrainReservation",
            "reservationNumber": "T1",
            "reservationFor": {
                "@type": "TrainTrip",
                "departureStation": {
                    "@type": "TrainStation",
                    "name": "Genève",
                    "address": address("Genève", "CH"),
                },
                "arrivalStation": {
                    "@type": "TrainStation",
                    "name": "Milano Centrale",
                    "address": address("Milano", "IT"),
                },
                "departureTime": "2026-07-08T08:00:00+02:00",
                "arrivalTime": "2026-07-08T12:00:00+02:00",
            },
        }
    )


class World:
    def __init__(self, folder: Path, home: str | None, *bookings: Any) -> None:
        self.settings = SettingsFile(folder / "settings.json")
        self.settings.save_option(WELCOMED, True)
        if home:
            self.settings.save_home_country(home)
        store = InMemoryReservationStore()
        asyncio.run(store.add(None, list(bookings)))
        start = bookings[0].departure.time if bookings[0].departure else None
        from datetime import datetime, timedelta

        now = (start or datetime.fromisoformat("2026-07-08T15:00:00+01:00")) - timedelta(days=1)
        self.shell = Shell(store=store, clock=lambda: now, options=self.settings)
        self.shell.mount(cast(ft.Page, FakePage(width=1000)))
        asyncio.run(self.shell.refresh())

    def borders(self) -> list[list[str]]:
        """Each border card's lines."""
        return [
            texts(c)
            for c in walk(self.shell.body)
            if isinstance(c.data, dict) and "border" in c.data
        ]


@pytest.fixture
def world(tmp_path: Path) -> dict[str, Any]:
    return {"folder": tmp_path}


@scenario("S087.feature", "Flying from home")
def test_flying_from_home() -> None:
    pass


@scenario("S087.feature", "The chargers from home")
def test_the_chargers_from_home() -> None:
    pass


@given("home is France, and a trip whose first booking is a stay in London")
def from_france_to_london(world: dict[str, Any]) -> None:
    world["w"] = World(world["folder"], "FR", london_stay())


@given("home is France, and a trip from Switzerland to Italy")
def from_switzerland(world: dict[str, Any]) -> None:
    world["w"] = World(world["folder"], "FR", geneva_to_milan())
    world["swiss"] = World(world["folder"] / "swiss", None, geneva_to_milan())


@then('the trip starts with "Entering United Kingdom", plugs and driving side included')
def entering_uk(world: dict[str, Any]) -> None:
    [card] = world["w"].borders()
    assert "Entering United Kingdom" in card
    assert "Plugs: type G; C and E need an adapter" in card
    assert "Traffic drives on the left" in card


@then("the card for Italy needs no adapter for French plugs, unlike Swiss ones")
def french_chargers(world: dict[str, Any]) -> None:
    italy = next(c for c in world["w"].borders() if "Entering Italy" in c)
    assert not any(line.startswith("Plugs") for line in italy)
    [swiss_italy] = world["swiss"].borders()
    assert "Plugs: types C, F and L; J needs an adapter" in swiss_italy


# --- around the scenarios ---


def test_preferences_offer_the_home_country(tmp_path: Path) -> None:
    settings = SettingsFile(tmp_path / "settings.json")
    page = FakePage(width=1000)
    account = Account(settings, MemoryPasswords(), lambda *_: FakeNextcloud([]))
    shell = Shell(store=InMemoryReservationStore(), account=account, options=settings)
    shell.mount(cast(ft.Page, page))
    asyncio.run(shell.open_preferences())
    menu = tagged(page.dialog, "home_country")
    assert menu.value is None  # nothing chosen, no region on this machine
    assert any(o.key == "FR" and o.text == "France" for o in menu.options)
    menu.value = "PT"
    menu.on_select(type("E", (), {"control": menu})())
    assert settings.home_country() == "PT"


def test_the_device_region_is_the_first_guess(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LANG", "fr_FR.UTF-8")
    world = World(tmp_path, None, london_stay())
    [card] = world.borders()
    assert "Entering United Kingdom" in card


def test_without_a_home_country_a_trip_abroad_starts_without_a_card(tmp_path: Path) -> None:
    assert World(tmp_path, None, london_stay()).borders() == []


def test_a_home_chosen_in_preferences_shows_once_they_close(tmp_path: Path) -> None:
    world = World(tmp_path, None, london_stay())
    assert world.borders() == []
    world.settings.save_home_country("FR")
    world.shell._on_close_preferences(None)
    assert len(world.borders()) == 1


def test_on_a_phone_the_home_country_menu_opens_no_keyboard(tmp_path: Path) -> None:
    """Tried on a phone (2026-12-28): an editable menu opened the keyboard, the window
    shrank, and Flutter closed the menu at once; on a phone it is a plain list."""
    settings = SettingsFile(tmp_path / "settings.json")
    account = Account(settings, MemoryPasswords(), lambda *_: FakeNextcloud([]))
    for platform, typed in ((ft.PagePlatform.ANDROID, False), (ft.PagePlatform.LINUX, True)):
        page = FakePage(width=400, platform=platform)
        shell = Shell(store=InMemoryReservationStore(), account=account, options=settings)
        shell.mount(cast(ft.Page, page))
        asyncio.run(shell.open_preferences())
        menu = tagged(page.dialog, "home_country")
        assert (menu.editable, menu.enable_filter) == (typed, typed), platform
