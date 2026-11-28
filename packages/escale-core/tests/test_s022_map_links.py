"""S022 — what "Open in a map app" hands to the system: a ``geo:`` URI, and an
OpenStreetMap link when no app takes ``geo:``."""

from __future__ import annotations

from typing import Any

from escale_core.maps import map_links

HOTEL: dict[str, Any] = {
    "@type": "LodgingBusiness",
    "name": "Hôtel du Nord",
    "address": {
        "@type": "PostalAddress",
        "streetAddress": "102 Quai de Jemmapes",
        "postalCode": "75010",
        "addressLocality": "Paris",
    },
    "geo": {"@type": "GeoCoordinates", "latitude": 48.8721, "longitude": 2.3651},
}


def test_coordinates_and_a_name() -> None:
    links = map_links(HOTEL)
    assert links is not None
    assert links.geo == "geo:48.8721,2.3651?q=48.8721,2.3651(H%C3%B4tel%20du%20Nord)"
    assert (
        links.web == "https://www.openstreetmap.org/?mlat=48.8721&mlon=2.3651#map=17/48.8721/2.3651"
    )


def test_only_an_address() -> None:
    links = map_links({**HOTEL, "geo": None})
    assert links is not None
    assert links.geo == "geo:0,0?q=102%20Quai%20de%20Jemmapes%2C%2075010%20Paris"
    assert links.web == (
        "https://www.openstreetmap.org/search?query=102+Quai+de+Jemmapes%2C+75010+Paris"
    )


def test_coordinates_as_strings_and_no_name() -> None:
    place = {"geo": {"latitude": "45.75", "longitude": "4.85"}}
    links = map_links(place)
    assert links is not None and links.geo == "geo:45.75,4.85?q=45.75,4.85"


def test_a_name_only_has_no_link() -> None:
    assert map_links({"@type": "LodgingBusiness", "name": "Hôtel du Nord"}) is None
    assert map_links(None) is None


def test_invalid_coordinates_fall_back_to_the_address() -> None:
    links = map_links({**HOTEL, "geo": {"latitude": 123, "longitude": 2.3}})
    assert links is not None and links.geo.startswith("geo:0,0?q=102")


def test_coordinates_keep_their_precision() -> None:
    links = map_links({"geo": {"latitude": 48.872134, "longitude": 2.365187}})
    assert links is not None and links.geo.startswith("geo:48.872134,2.365187?")
