"""S039 — online services: declared in the core, off by default, checked by the adapter
itself, and no module reaches the network without being declared."""

from __future__ import annotations

import asyncio
import re
from pathlib import Path
from typing import Any

import pytest
from pytest_bdd import given, scenarios, then, when

import escale_core
from escale_core.osm import Nominatim, OpenStreetMap, Overpass
from escale_core.sources import (
    ACCOUNT,
    NETWORK_MODULES,
    OSM_PLACES,
    SOURCES,
    TRANSPORT,
    SourceOff,
)

scenarios("S039.feature")

NETWORK = re.compile(
    r"^\s*(import|from)\s+"
    r"(urllib\.request|http\.client|socket|caldav|httpx|requests|aiohttp|niquests|escale_core\.http)\b"
    r"|^\s*from\s+escale_core\s+import\s+(.*,\s*)?http\b",
    re.M,
)


class Counting:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def __call__(self, url: str, headers: dict[str, str], data: bytes | None = None) -> Any:
        self.calls.append(url)
        return []


async def _no_sleep(_: float) -> None:
    return None


def osm(on: bool, fetch: Counting) -> OpenStreetMap:
    return OpenStreetMap(Nominatim(fetch, sleep=_no_sleep), Overpass(fetch), allowed=lambda: on)


@pytest.fixture
def world() -> dict[str, Any]:
    return {"fetch": Counting()}


@given('the source "Places from OpenStreetMap" is off')
def off(world: dict[str, Any]) -> None:
    world["osm"] = osm(False, world["fetch"])


@given('the source "Places from OpenStreetMap" is on')
def on(world: dict[str, Any]) -> None:
    world["osm"] = osm(True, world["fetch"])


@when("a stay is searched in OpenStreetMap")
def search(world: dict[str, Any]) -> None:
    try:
        asyncio.run(world["osm"].search("Hôtel du Nord", "Paris"))
    except SourceOff as e:
        world["refused"] = e


@then("no request is made")
def nothing_sent(world: dict[str, Any]) -> None:
    assert world["fetch"].calls == []
    assert isinstance(world.get("refused"), SourceOff)


@then("Nominatim is asked")
def asked(world: dict[str, Any]) -> None:
    [url] = world["fetch"].calls
    assert url.startswith("https://nominatim.openstreetmap.org/")


@given("the core's modules")
def modules(world: dict[str, Any]) -> None:
    root = Path(escale_core.__file__).parent
    world["reaching"] = {
        ".".join(p.relative_to(root).with_suffix("").parts)
        for p in root.rglob("*.py")
        if NETWORK.search(p.read_text())
    }


@then("every module that can reach the network is declared with its source or as the account")
def declared(world: dict[str, Any]) -> None:
    assert world["reaching"] == set(NETWORK_MODULES)
    keys = {s.key for s in SOURCES} | {ACCOUNT, TRANSPORT}
    assert set(NETWORK_MODULES.values()) <= keys


# --- details ---


def test_nearby_is_refused_too_when_off() -> None:
    fetch = Counting()
    with pytest.raises(SourceOff):
        asyncio.run(osm(False, fetch).nearby("Gare du Nord", 500))
    assert fetch.calls == []


def test_each_source_says_what_it_sends_and_to_whom() -> None:
    [places] = [s for s in SOURCES if s.key == OSM_PLACES]
    assert places.title == "Places from OpenStreetMap"
    assert places.hosts == ("nominatim.openstreetmap.org", "overpass-api.de")
    for source in SOURCES:
        assert source.sends and all(host in source.sends for host in source.hosts)


def test_the_hosts_a_module_calls_are_its_source_s() -> None:
    root = Path(escale_core.__file__).parent
    for module, key in NETWORK_MODULES.items():
        if key in (ACCOUNT, TRANSPORT):
            continue
        text = (root / (module.replace(".", "/") + ".py")).read_text()
        constants = re.findall(r'^[A-Z_]+ = "https://([^/"]+)', text, re.M)
        [source] = [s for s in SOURCES if s.key == key]
        if not source.hosts:  # the issuer's, named in the user's data (S045a)
            assert not constants, (module, constants)
            continue
        assert constants and set(constants) <= set(source.hosts), (module, constants)
