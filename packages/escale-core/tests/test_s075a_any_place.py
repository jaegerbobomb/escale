"""S075a — an event's or a table's place found in OpenStreetMap: any kind of place, only
the empty fields filled; an event's place is its venue."""

from __future__ import annotations

import asyncio
from typing import Any

from escale_core.importer import reservation_from_jsonld
from escale_core.maps import map_links, place_of
from escale_core.osm import Nominatim, OpenStreetMap, located, places, venue_query, with_place
from escale_core.venue_edit import event_fields, restaurant_fields

BANDIA: dict[str, Any] = {  # made up after Nominatim's jsonv2 shape; not a real answer
    "osm_type": "way",
    "osm_id": 4242,
    "lat": "14.5891",
    "lon": "-17.0094",
    "category": "leisure",
    "type": "nature_reserve",
    "name": "Réserve naturelle de Bandia",
    "address": {"village": "Bandia", "country_code": "sn"},
    "extratags": {"website": "https://example.org/bandia"},
}
NAMELESS: dict[str, Any] = {"category": "highway", "type": "road", "lat": "1", "lon": "2"}


def event(**venue: Any) -> Any:
    found = reservation_from_jsonld(
        {
            "@type": "EventReservation",
            "reservationFor": {
                "@type": "Event",
                "name": "Safari",
                "startDate": "2026-11-25T16:00:00+00:00",
                "location": {"@type": "Place", **venue},
            },
        },
        (),
    )
    assert found is not None
    return found


def table(**place: Any) -> Any:
    found = reservation_from_jsonld(
        {
            "@type": "FoodEstablishmentReservation",
            "startTime": "2026-11-25T20:00:00+00:00",
            "reservationFor": {"@type": "FoodEstablishment", **place},
        },
        (),
    )
    assert found is not None
    return found


def test_any_kind_of_place_is_a_candidate() -> None:
    [found] = places([BANDIA, NAMELESS])
    assert (found.name, found.kind, found.city, found.country) == (
        "Réserve naturelle de Bandia",
        "Nature reserve",
        "Bandia",
        "SN",
    )
    assert (found.latitude, found.longitude) == ("14.5891", "-17.0094")
    assert found.osm_url == "https://www.openstreetmap.org/way/4242"


def test_a_venue_without_coordinates_is_looked_up_by_its_name_and_town() -> None:
    assert venue_query(event(name="Réserve naturelle de Bandia")) == (
        "Réserve naturelle de Bandia",
        "",
    )
    paris = {"addressLocality": "Paris"}
    assert venue_query(table(name="Le Grand Café", address=paris)) == ("Le Grand Café", "Paris")
    located_already = event(name="Philharmonie", geo={"latitude": 48.89, "longitude": 2.39})
    assert venue_query(located_already) is None
    assert venue_query(event()) is None  # nothing to look for


def test_the_chosen_place_fills_the_venues_empty_fields() -> None:
    [found] = places([BANDIA])
    r = located(event(name="Réserve naturelle de Bandia"), found)
    f = event_fields(r)
    assert (f.venue_city, f.venue_country) == ("Bandia", "SN")
    assert (f.venue_latitude, f.venue_longitude) == ("14.5891", "-17.0094")
    assert f.name == "Safari"  # the event keeps its own name
    assert r.raw["reservationFor"]["location"]["sameAs"] == found.osm_url
    assert map_links(place_of(r)) is not None


def test_what_was_typed_stays() -> None:
    [found] = places([BANDIA])
    r = located(table(name="Chez Fatou", address={"addressLocality": "Mbour"}), found)
    f = restaurant_fields(r)
    assert (f.name, f.city, f.latitude) == ("Chez Fatou", "Mbour", "14.5891")
    assert f.website == "https://example.org/bandia"


def test_the_editors_fields_are_filled_too() -> None:
    [found] = places([BANDIA])
    typed = event_fields(event(name="Réserve naturelle de Bandia"))
    filled = with_place(typed, found)
    assert (filled.venue_city, filled.venue_latitude) == ("Bandia", "14.5891")
    assert filled.venue_name == "Réserve naturelle de Bandia"


def test_an_events_place_is_its_venue() -> None:
    venue = {"name": "Philharmonie", "address": {"addressLocality": "Paris"}}
    assert (place_of(event(**venue)) or {}).get("name") == "Philharmonie"
    assert (place_of(table(name="Le Grand Café")) or {}).get("name") == "Le Grand Café"


def test_the_search_asks_for_any_place_and_the_source_must_be_on() -> None:
    asked: list[str] = []

    def fetch(url: str, headers: dict[str, str], data: bytes | None = None) -> Any:
        asked.append(url)
        return [BANDIA]

    osm = OpenStreetMap(Nominatim(fetch=fetch, sleep=_no_sleep), allowed=lambda: True)
    [found] = asyncio.run(osm.find("Réserve naturelle de Bandia", ""))
    assert found.kind == "Nature reserve"
    assert "Bandia" in asked[0] and "%2C+" not in asked[0]  # no empty town after a comma
    off = OpenStreetMap(Nominatim(fetch=fetch, sleep=_no_sleep))
    try:
        asyncio.run(off.find("Réserve naturelle de Bandia", ""))
    except Exception as e:
        assert type(e).__name__ == "SourceOff"
    else:
        raise AssertionError("searched with the source off")


async def _no_sleep(_: float) -> None:
    return None
