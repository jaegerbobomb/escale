"""The online services Escale may call (S039), and which module calls them.

Each service is a *source* the user turns on in Preferences, Online services; all are
off by default. An adapter is told whether its source is on and raises ``SourceOff``
before any request when it is not. The user's Nextcloud is not a source: it is the
account they set up (S006). A test reads the core's modules: one that can reach the
network and is not in ``NETWORK_MODULES`` fails it.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

OSM_PLACES = "osm_places"
ACCOUNT = "account"
"""Not a source: the user's own Nextcloud, reached once they set up the account."""


@dataclass(frozen=True)
class Source:
    key: str
    """Its key in the settings (``settings.NetworkSources``)."""
    title: str
    sends: str
    """What it sends, and to whom: shown under its switch."""
    hosts: tuple[str, ...]


SOURCES: tuple[Source, ...] = (
    Source(
        OSM_PLACES,
        "Places from OpenStreetMap",
        "Completes a stay's address and contact, and finds places to stay nearby. Sends "
        "the hotel's name and town, or the place searched, to Nominatim "
        "(nominatim.openstreetmap.org) and Overpass (overpass-api.de).",
        ("nominatim.openstreetmap.org", "overpass-api.de"),
    ),
)

NETWORK_MODULES: Mapping[str, str] = {
    "osm": OSM_PLACES,
    "adapters.nextcloud_dav": ACCOUNT,
}
"""Every core module that can reach the network -> its source, or the account."""


class SourceOff(Exception):
    """A request was about to go to a source the user has not turned on."""

    def __init__(self, key: str) -> None:
        super().__init__(f"the online service {key!r} is off")
        self.key = key
