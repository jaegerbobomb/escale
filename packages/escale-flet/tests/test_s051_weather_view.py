"""S051 — a weather chip on the cards of the trip on screen, once the source is on."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, cast

import flet as ft

from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.importer import reservation_from_jsonld
from escale_core.passwords import MemoryPasswords
from escale_core.settings import NetworkSources, SettingsFile
from escale_core.sources import WEATHER
from escale_core.store import InMemoryReservationStore
from escale_core.trips import group
from escale_core.weather import DayWeather, Hour, MetNorway
from escale_flet.demo import LONDON_TRIP, with_geo
from escale_flet.shell import WELCOMED, Shell
from escale_flet.testing import FakePage, texts, walk
from escale_flet.timeline import segment_ref, trip_view

LEAVES = datetime.fromisoformat(LONDON_TRIP[0]["reservationFor"]["departureTime"])


def chips(view: Any) -> dict[str, str]:
    return {
        c.data["weather"]: c.data["text"]
        for c in walk(view)
        if isinstance(c.data, dict) and "weather" in c.data
    }


def test_the_card_shows_the_day_s_weather() -> None:
    found = [reservation_from_jsonld(e, ()) for e in LONDON_TRIP]
    [trip] = group([r for r in found if r])
    weather = {segment_ref(trip.reservations[0]): DayWeather(13.6, 22.4, "clearsky_day")}
    shown = trip_view(trip, LEAVES - timedelta(minutes=40), weather=weather)
    assert chips(shown) == {"ESC-T1": "14–22 °C"}


class Fetch:
    def __init__(self) -> None:
        self.calls = 0

    def __call__(self, url: str, headers: dict[str, str]) -> Any:
        self.calls += 1
        at = LEAVES.replace(hour=0)
        return {
            "properties": {
                "timeseries": [
                    {
                        "time": (at + timedelta(hours=h)).isoformat(),
                        "data": {"instant": {"details": {"air_temperature": 15 + h % 6}}},
                    }
                    for h in range(48)
                ]
            }
        }


def world(tmp_path: Path, on: bool) -> tuple[Shell, Fetch]:
    settings = SettingsFile(tmp_path / "settings.json")
    settings.save_option(WELCOMED, True)
    sources = NetworkSources(settings)
    sources.set(WEATHER, on)
    store = InMemoryReservationStore()
    found = [reservation_from_jsonld(e, ()) for e in with_geo(LONDON_TRIP)]
    asyncio.run(store.add(None, [r for r in found if r]))
    fetch = Fetch()
    shell = Shell(
        store=store,
        clock=lambda: LEAVES - timedelta(minutes=40),
        sources=sources,
        options=settings,
        weather=MetNorway(fetch, allowed=lambda: sources.enabled(WEATHER)),
        account=Account(settings, MemoryPasswords(), lambda *_: FakeNextcloud()),
    )
    shell.mount(cast(ft.Page, FakePage(width=1000)))
    asyncio.run(shell.refresh())
    return shell, fetch


def test_the_trip_on_screen_gains_its_weather(tmp_path: Path) -> None:
    shell, fetch = world(tmp_path, on=True)
    assert chips(shell.body) == {"ESC-T1": "15–20 °C"}  # arriving in London
    assert fetch.calls == 2  # London, and Paris for the way back (out of the answer)


def test_source_off_no_chip_no_request(tmp_path: Path) -> None:
    shell, fetch = world(tmp_path, on=False)
    assert chips(shell.body) == {} and fetch.calls == 0


def test_hour_type_is_public() -> None:
    assert Hour(LEAVES, 1.0, None).temperature == 1.0


def test_a_trip_opened_from_my_trips_gains_its_weather(tmp_path: Path) -> None:
    shell, _ = world(tmp_path, on=True)
    shell._weather = {}
    from escale_flet.shell import Tab

    shell.select(Tab.TRIPS)
    shell.open_trip(shell.trips[0])
    assert chips(shell.body) == {"ESC-T1": "15–20 °C"}


def note(shell: Shell) -> str:
    asyncio.run(shell.open_preferences())
    page = cast(FakePage, shell._page)
    [row] = [
        c for c in walk(page.dialog) if isinstance(c.data, dict) and c.data.get("source") == WEATHER
    ]
    return " ".join(texts(row))


def test_preferences_say_when_the_weather_failed(tmp_path: Path) -> None:
    class Broken(Fetch):
        def __call__(self, url: str, headers: dict[str, str]) -> Any:
            raise OSError("CERTIFICATE_VERIFY_FAILED")

    shell, _ = world(tmp_path, on=True)
    shell.weather = MetNorway(Broken(), allowed=lambda: True)
    asyncio.run(shell.load_weather())
    assert "Weather failed" in note(shell) and "CERTIFICATE_VERIFY_FAILED" in note(shell)


def test_preferences_say_when_no_place_has_coordinates(tmp_path: Path) -> None:
    settings = SettingsFile(tmp_path / "settings.json")
    settings.save_option(WELCOMED, True)
    sources = NetworkSources(settings)
    sources.set(WEATHER, True)
    store = InMemoryReservationStore()
    found = [reservation_from_jsonld(e, ()) for e in LONDON_TRIP]  # no geo
    asyncio.run(store.add(None, [r for r in found if r]))
    shell = Shell(
        store=store,
        clock=lambda: LEAVES - timedelta(minutes=40),
        sources=sources,
        options=settings,
        weather=MetNorway(Fetch(), allowed=lambda: True),
        account=Account(settings, MemoryPasswords(), lambda *_: FakeNextcloud()),
    )
    shell.mount(cast(ft.Page, FakePage(width=1000)))
    asyncio.run(shell.refresh())
    assert "no booking with coordinates" in note(shell).lower()


def test_preferences_say_when_it_last_worked(tmp_path: Path) -> None:
    shell, _ = world(tmp_path, on=True)
    assert "1 forecast" in note(shell)
