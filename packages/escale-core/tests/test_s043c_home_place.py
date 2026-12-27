"""S043c — the home place: found by address through Transitous, kept on this device."""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

from escale_core.adapters.transitous_addresses import TransitousAddresses
from escale_core.home_place import FinderOff, FinderUnreachable, GatedFinder, HomePlace
from escale_core.settings import SettingsFile

ANSWER: list[dict[str, Any]] = [
    {
        "type": "ADDRESS",
        "name": "10 Rue de Rivoli",
        "lat": 48.8556,
        "lon": 2.3602,
        "country": "FR",
        "areas": [
            {"name": "France", "adminLevel": 2.0, "default": False},
            {"name": "Paris", "adminLevel": 8.0, "default": True},
            {"name": "Paris 4e Arrondissement", "adminLevel": 9.0, "default": False},
        ],
    },
    {"type": "ADDRESS", "name": "10 Rue de Rivoli", "lat": 48.0, "lon": 7.0, "areas": []},
    {"type": "ADDRESS", "name": "No point"},
]


class Fetch:
    def __init__(self, answer: object = ANSWER, error: Exception | None = None) -> None:
        self.answer, self.error = answer, error
        self.urls: list[str] = []

    def __call__(self, url: str, headers: Mapping[str, str]) -> object:
        self.urls.append(url)
        if self.error is not None:
            raise self.error
        return self.answer


def test_an_address_is_found_with_its_town() -> None:
    fetch = Fetch()
    found = asyncio.run(TransitousAddresses(fetch).find("10 rue de Rivoli, Paris"))
    assert found == [
        HomePlace("10 Rue de Rivoli, Paris", 48.8556, 2.3602),
        HomePlace("10 Rue de Rivoli", 48.0, 7.0),
    ]
    [url] = fetch.urls
    assert url.startswith("https://api.transitous.org/api/v1/geocode?")
    assert "type=ADDRESS" in url and "text=10+rue+de+Rivoli%2C+Paris" in url


def test_nothing_is_asked_while_transitous_is_off() -> None:
    fetch = Fetch()
    finder = GatedFinder(TransitousAddresses(fetch), allowed=lambda: False)
    with pytest.raises(FinderOff):
        asyncio.run(finder.find("10 rue de Rivoli"))
    assert fetch.urls == []


def test_an_unreachable_transitous_is_told() -> None:
    finder = TransitousAddresses(Fetch(error=OSError("HTTP 503")))
    with pytest.raises(FinderUnreachable):
        asyncio.run(finder.find("10 rue de Rivoli"))
    with pytest.raises(FinderUnreachable):
        asyncio.run(TransitousAddresses(Fetch(answer={"error": "x"})).find("x"))


def test_kept_on_the_device_until_removed(tmp_path: Path) -> None:
    settings = SettingsFile(tmp_path / "settings.json")
    assert settings.home_place() is None
    home = HomePlace("10 Rue de Rivoli, Paris", 48.8556, 2.3602)
    settings.save_home_place(home)
    assert SettingsFile(tmp_path / "settings.json").home_place() == home
    settings.save_home_place(None)
    assert settings.home_place() is None
