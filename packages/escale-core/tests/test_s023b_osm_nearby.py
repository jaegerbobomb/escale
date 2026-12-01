"""S023b — places to stay near a place, from OpenStreetMap: a town located with
Nominatim, the lodgings around it from Overpass, sorted by distance."""

from __future__ import annotations

import asyncio
from typing import Any

from escale_core.osm import Candidate, Nominatim, OpenStreetMap, Overpass, around, stay_fields

TOWN = [{"lat": "45.7640", "lon": "4.8357", "category": "boundary", "type": "administrative"}]
AROUND: dict[str, Any] = {
    "elements": [
        {
            "type": "node",
            "id": 1,
            "lat": 45.7700,
            "lon": 4.8357,
            "tags": {"tourism": "guest_house", "name": "Far house"},
        },
        {
            "type": "way",
            "id": 2,
            "center": {"lat": 45.7650, "lon": 4.8357},
            "tags": {
                "tourism": "hotel",
                "name": "Hôtel Close",
                "stars": "3",
                "addr:housenumber": "5",
                "addr:street": "Rue de la Charité",
                "addr:postcode": "69002",
                "addr:city": "Lyon",
                "phone": "+33 4 00 00 00 00",
            },
        },
        {"type": "node", "id": 3, "lat": 45.76, "lon": 4.83, "tags": {"tourism": "hotel"}},
        {
            "type": "node",
            "id": 4,
            "lat": 45.76,
            "lon": 4.83,
            "tags": {"tourism": "museum", "name": "M"},
        },
    ]
}


def test_lodgings_around_a_point_nearest_first() -> None:
    close, far = around(AROUND, 45.7640, 4.8357)
    assert (close.name, close.kind, close.stars) == ("Hôtel Close", "Hotel", "3")
    assert (close.street, close.postal_code, close.city) == ("5 Rue de la Charité", "69002", "Lyon")
    assert close.osm_url == "https://www.openstreetmap.org/way/2"
    assert close.distance is not None and 100 < close.distance < 120  # about 111 m
    assert far.name == "Far house" and far.distance is not None and far.distance > 600


def test_a_candidate_fills_a_new_stay() -> None:
    close = around(AROUND, 45.7640, 4.8357)[0]
    f = stay_fields(close)
    assert (f.name, f.street, f.city, f.telephone) == (
        "Hôtel Close",
        "5 Rue de la Charité",
        "Lyon",
        "+33 4 00 00 00 00",
    )
    assert (f.latitude, f.longitude) == ("45.765", "4.8357")
    assert f.check_in_date == ""  # dates are left to the user


def test_nearby_locates_the_town_then_asks_overpass() -> None:
    calls: list[tuple[str, bytes | None]] = []

    def fetch(url: str, headers: dict[str, str], data: bytes | None = None) -> Any:
        calls.append((url, data))
        return TOWN if "nominatim" in url else AROUND

    async def no_wait(_: float) -> None:
        return None

    osm = OpenStreetMap(Nominatim(fetch, no_wait), Overpass(fetch), allowed=lambda: True)

    async def go() -> list[Candidate]:
        return await osm.nearby("Lyon", 2000)

    found = asyncio.run(go())
    assert [c.name for c in found] == ["Hôtel Close", "Far house"]
    (first, _), (second, query) = calls
    assert first.startswith("https://nominatim.openstreetmap.org/search?") and "q=Lyon" in first
    assert second == "https://overpass-api.de/api/interpreter"
    assert query is not None
    text = query.decode()
    assert "around%3A2000%2C45.764%2C4.8357" in text and "out+center" in text


def test_an_unknown_place_finds_nothing() -> None:
    def fetch(url: str, headers: dict[str, str], data: bytes | None = None) -> Any:
        return []

    async def no_wait(_: float) -> None:
        return None

    osm = OpenStreetMap(Nominatim(fetch, no_wait), Overpass(fetch), allowed=lambda: True)
    assert asyncio.run(osm.nearby("Nowhere", 2000)) == []
