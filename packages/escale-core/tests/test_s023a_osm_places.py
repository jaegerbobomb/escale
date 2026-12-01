"""S023a — completing a stay from OpenStreetMap: Nominatim's answer read as candidates,
only the empty fields filled, the network source off by default."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import pytest

from escale_core.importer import reservation_from_jsonld
from escale_core.osm import (
    Nominatim,
    candidates,
    completed,
    needs_completion,
)
from escale_core.settings import NetworkSources, SettingsFile
from escale_core.sources import OSM_PLACES

ANSWER: list[dict[str, Any]] = [
    {
        "osm_type": "node",
        "osm_id": 123456,
        "lat": "48.8721",
        "lon": "2.3651",
        "category": "tourism",
        "type": "hotel",
        "name": "Hôtel du Nord",
        "address": {
            "house_number": "102",
            "road": "Quai de Jemmapes",
            "postcode": "75010",
            "city": "Paris",
            "country_code": "fr",
        },
        "extratags": {"phone": "+33 1 40 40 78 78", "website": "https://www.hoteldunord.org"},
    },
    {  # a restaurant of the same name: not a place to stay
        "osm_type": "way",
        "osm_id": 9,
        "lat": "48.87",
        "lon": "2.36",
        "category": "amenity",
        "type": "restaurant",
        "name": "Hôtel du Nord",
        "address": {"city": "Paris"},
    },
    {
        "osm_type": "way",
        "osm_id": 77,
        "lat": "48.85",
        "lon": "2.35",
        "category": "tourism",
        "type": "guest_house",
        "name": "Hôtel du Nord annexe",
        "address": {"village": "Paris", "country_code": "fr"},
        "extratags": {"contact:email": "annexe@example.org"},
    },
]


def stay(**place: Any) -> Any:
    element = {
        "@type": "LodgingReservation",
        "checkinTime": "2027-07-08T15:00:00+02:00",
        "checkoutTime": "2027-07-10T11:00:00+02:00",
        "reservationFor": {
            "@type": "LodgingBusiness",
            "name": "Hôtel du Nord",
            "address": {"@type": "PostalAddress", "addressLocality": "Paris"},
            **place,
        },
    }
    r = reservation_from_jsonld(element, ("d",))
    assert r is not None
    return r


def test_the_answer_becomes_lodging_candidates() -> None:
    first, second = candidates(ANSWER)
    assert (first.name, first.kind, first.street, first.postal_code, first.city) == (
        "Hôtel du Nord",
        "Hotel",
        "102 Quai de Jemmapes",
        "75010",
        "Paris",
    )
    assert (first.country, first.latitude, first.longitude) == ("FR", "48.8721", "2.3651")
    assert first.telephone == "+33 1 40 40 78 78"
    assert first.osm_url == "https://www.openstreetmap.org/node/123456"
    assert (second.kind, second.city, second.email) == (
        "Guest house",
        "Paris",
        "annexe@example.org",
    )


def test_a_stay_needs_completing_when_it_has_a_name_and_a_town_but_gaps() -> None:
    assert needs_completion(stay())
    complete = stay(
        address={
            "@type": "PostalAddress",
            "streetAddress": "1 rue X",
            "addressLocality": "Paris",
        },
        geo={"latitude": 48.8, "longitude": 2.3},
        telephone="+33 1",
    )
    assert not needs_completion(complete)
    no_town = stay(address={"@type": "PostalAddress"})
    assert not needs_completion(no_town)


def test_completing_fills_only_the_empty_fields() -> None:
    mine = stay(telephone="+33 6 00 00 00 00")
    new = completed(mine, candidates(ANSWER)[0])
    place = new.raw["reservationFor"]
    assert place["name"] == "Hôtel du Nord"
    assert place["telephone"] == "+33 6 00 00 00 00"  # typed by the user, kept
    assert place["address"]["streetAddress"] == "102 Quai de Jemmapes"
    assert place["address"]["postalCode"] == "75010"
    assert place["address"]["addressCountry"] == "FR"
    assert place["geo"]["latitude"] == 48.8721
    assert place["url"] == "https://www.hoteldunord.org"
    assert place["sameAs"] == "https://www.openstreetmap.org/node/123456"
    assert new.raw["checkinTime"] == mine.raw["checkinTime"]
    assert new.subject_of == ("d",)


def test_network_sources_are_off_until_turned_on(tmp_path: Path) -> None:
    settings = SettingsFile(tmp_path / "settings.json")
    sources = NetworkSources(settings)
    assert not sources.enabled(OSM_PLACES)
    sources.set(OSM_PLACES, True)
    assert NetworkSources(SettingsFile(tmp_path / "settings.json")).enabled(OSM_PLACES)
    assert settings.account().url == ""  # other settings untouched


def test_nominatim_asks_once_names_escale_and_waits_between_requests() -> None:
    asked: list[tuple[str, dict[str, str]]] = []
    slept: list[float] = []
    clock = [100.0]

    def fetch(url: str, headers: dict[str, str]) -> Any:
        asked.append((url, headers))
        return ANSWER

    async def sleep(seconds: float) -> None:
        slept.append(seconds)
        clock[0] += seconds

    service = Nominatim(fetch=fetch, sleep=sleep, now=lambda: clock[0])

    async def twice() -> None:
        assert len(await service.search("Hôtel du Nord", "Paris")) == 2
        assert len(await service.search("Hôtel du Nord", "Paris")) == 2  # cached
        await service.search("Hôtel de Paris", "Lyon")

    asyncio.run(twice())
    assert len(asked) == 2
    url, headers = asked[0]
    assert url.startswith("https://nominatim.openstreetmap.org/search?")
    assert "q=H%C3%B4tel+du+Nord%2C+Paris" in url
    assert "format=jsonv2" in url and "extratags=1" in url and "addressdetails=1" in url
    assert headers["User-Agent"].startswith("Escale/")
    assert slept and slept[0] == pytest.approx(1.0)
