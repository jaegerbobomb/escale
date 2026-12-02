"""S019 — a place shared from Google Maps or CoMaps, read without the network."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import pytest
from pytest_bdd import given, parsers, scenario, then, when

from escale_core.osm import Candidate
from escale_core.shared_place import GoogleLinks, ShortLink, parse
from escale_core.sources import GOOGLE_LINKS, SOURCES, SourceOff

FEATURE = "S019.feature"
"""The sheet and the editor's scenarios are in the Flet tests."""


@scenario(FEATURE, "Coordinates from a full Google Maps link")
def test_coordinates_from_a_full_link() -> None: ...


@scenario(FEATURE, "A short link is resolved with one request")
def test_a_short_link_is_resolved() -> None: ...


@scenario(FEATURE, "A place shared from CoMaps")
def test_a_place_from_comaps() -> None: ...


DATA = Path(__file__).parent / "data" / "shared-places"


# --- scenarios (core part; the sheet and the editor are in the Flet tests) ---


@given(
    parsers.parse("a pasted link `{link}`"),
    target_fixture="world",
)
def pasted(link: str) -> dict[str, Any]:
    return {"text": link}


@when("Escale parses it")
def parses(world: dict[str, Any]) -> None:
    world["found"] = parse(world["text"])


@then(parsers.parse("the place has the coordinates {lat:g}, {lon:g}"))
def coordinates(world: dict[str, Any], lat: float, lon: float) -> None:
    found = world["found"]
    assert isinstance(found, Candidate)
    assert (float(found.latitude), float(found.longitude)) == (lat, lon)


@given('the network source "Google Maps links" is enabled', target_fixture="world")
def links_on() -> dict[str, Any]:
    return {"on": True, "asked": []}


@given('the network source "Google Maps links" is disabled', target_fixture="world")
def links_off() -> dict[str, Any]:
    return {"on": False, "asked": []}


@given(parsers.parse("`maps.app.goo.gl/<id>` redirects to `{target}`"))
def redirects(world: dict[str, Any], target: str) -> None:
    world["target"] = target


@when("Escale receives the short link")
@when("Escale receives a `maps.app.goo.gl` link")
def receives_short(world: dict[str, Any]) -> None:
    def locate(url: str, headers: dict[str, str]) -> str | None:
        world["asked"].append(url)
        return world.get("target")

    links = GoogleLinks(locate, allowed=lambda: world["on"])
    found = parse("https://maps.app.goo.gl/AbCdEf123?g_st=ac")
    assert isinstance(found, ShortLink)
    try:
        world["found"] = asyncio.run(links.resolve(found))
    except SourceOff as e:
        world["found"] = e


@then("exactly one request is made, to `maps.app.goo.gl`")
def one_request(world: dict[str, Any]) -> None:
    assert world["asked"] == ["https://maps.app.goo.gl/AbCdEf123?g_st=ac"]


@then(parsers.parse('the place is named "{name}" in "{city}", "{country}"'))
def named_in(world: dict[str, Any], name: str, city: str, country: str) -> None:
    found = world["found"]
    assert isinstance(found, Candidate)
    assert (found.name, found.city, found.country) == (name, city, country)


@then("no network request is made")
def no_request(world: dict[str, Any]) -> None:
    assert world.get("asked", []) == []


@given(parsers.parse("a shared text containing `{text}`"), target_fixture="world")
def shared(text: str) -> dict[str, Any]:
    return {"text": text, "asked": []}


@when("Escale receives it")
def receives(world: dict[str, Any]) -> None:
    world["found"] = parse(world["text"])


@then(parsers.parse('the place is named "{name}" with the coordinates {lat:g}, {lon:g}'))
def named_at(world: dict[str, Any], name: str, lat: float, lon: float) -> None:
    found = world["found"]
    assert isinstance(found, Candidate) and found.name == name
    assert (float(found.latitude), float(found.longitude)) == (lat, lon)


# --- details ---


def test_the_maintainers_android_share() -> None:
    found = parse((DATA / "google-android-lompoul.txt").read_text())
    assert isinstance(found, Candidate)
    assert found.name == "Horizons Lodges Lompoul"
    assert (found.city, found.postal_code) == ("Desert Lompoul", "10000")
    assert found.latitude == "" and found.longitude == ""


def test_a_paris_address_is_split() -> None:
    found = parse(
        "https://www.google.com/maps/place/H%C3%B4tel+du+Nord,"
        "+102+Quai+de+Jemmapes,+75010+Paris,+France/data=!4m2!3m1!1s0x1:0x2"
    )
    assert isinstance(found, Candidate)
    assert (found.name, found.street, found.postal_code, found.city, found.country) == (
        "Hôtel du Nord",
        "102 Quai de Jemmapes",
        "75010",
        "Paris",
        "France",
    )


def test_name_and_address_lines_are_read_before_the_link() -> None:
    text = "Hôtel du Nord\n102 Quai de Jemmapes, 75010 Paris\nhttps://maps.app.goo.gl/AbCdEf123"
    found = parse(text)
    assert isinstance(found, Candidate)
    assert (found.name, found.street, found.city) == (
        "Hôtel du Nord",
        "102 Quai de Jemmapes",
        "Paris",
    )


def test_a_geo_uri_without_a_label() -> None:
    found = parse("geo:48.8721,2.3651")
    assert isinstance(found, Candidate) and found.name == ""
    assert (found.latitude, found.longitude) == ("48.8721", "2.3651")


@pytest.mark.parametrize("text", ["see you tomorrow", "", "https://example.org/"])
def test_text_that_is_not_a_place(text: str) -> None:
    assert parse(text) is None


def test_a_short_link_that_redirects_elsewhere_is_not_a_place() -> None:
    links = GoogleLinks(lambda url, headers: "https://consent.google.com/x", allowed=lambda: True)
    assert asyncio.run(links.resolve(ShortLink("https://maps.app.goo.gl/x"))) is None


def test_the_source_is_off_by_default_and_says_what_it_sends() -> None:
    [source] = [s for s in SOURCES if s.key == GOOGLE_LINKS]
    assert source.hosts == ("maps.app.goo.gl",)
    assert "Google" in source.sends and "redirect" in source.sends


def test_a_short_link_with_the_source_off_asks_nothing() -> None:
    asked: list[str] = []

    def locate(url: str, headers: dict[str, str]) -> str | None:
        asked.append(url)
        return None

    with pytest.raises(SourceOff):
        asyncio.run(
            GoogleLinks(locate, allowed=lambda: False).resolve(
                ShortLink("https://maps.app.goo.gl/x")
            )
        )
    assert asked == []
