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
from importlib.metadata import PackageNotFoundError, version

from escale_core.i18n import N_

OSM_PLACES = "osm_places"
WEATHER = "weather"
TRANSIT_LIVE = "transit_live"
GOOGLE_LINKS = "google_links"
PASS_UPDATES = "pass_updates"
TRANSPORT = "transport"
"""Not a source: the HTTP client (``escale_core.http``) the declared modules call."""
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
    """The hosts it calls; none when they are named by the user's data (a pass's
    issuer, S045a)."""


SOURCES: tuple[Source, ...] = (
    Source(
        OSM_PLACES,
        N_("Places from OpenStreetMap"),
        N_(
            "Completes a stay's address and contact, and finds places to stay nearby. Sends "
            "the hotel's name and town, or the place searched, to Nominatim "
            "(nominatim.openstreetmap.org) and Overpass (overpass-api.de)."
        ),
        ("nominatim.openstreetmap.org", "overpass-api.de"),
    ),
    Source(
        WEATHER,
        N_("Weather from MET Norway"),
        N_(
            "Shows the forecast of your trips' places for the next days. Sends the places' "
            "coordinates to MET Norway (api.met.no). Data from MET Norway, CC BY 4.0 "
            "(creativecommons.org/licenses/by/4.0), summarised by Escale per day."
        ),
        ("api.met.no",),
    ),
    Source(
        TRANSIT_LIVE,
        N_("Live trains from Transitous"),
        N_(
            "Shows delays, platforms and cancellations of your trains and buses. Sends their "
            "stations' coordinates or names and their times to Transitous "
            "(api.transitous.org), and the address you search for as your home place. Data "
            "from Transitous's sources (transitous.org/sources), "
            "\u00a9 OpenStreetMap contributors."
        ),
        ("api.transitous.org",),
    ),
    Source(
        GOOGLE_LINKS,
        N_("Google Maps links"),
        N_(
            "Reads a place shared from Google Maps as a stay. Sends each shared short link "
            "(maps.app.goo.gl) to Google once, without following its redirect: no cookie, no "
            "page read."
        ),
        ("maps.app.goo.gl",),
    ),
    Source(
        PASS_UPDATES,
        N_("Pass updates"),
        N_(
            "Fetches the newer versions of your boarding passes, for a new gate, seat or "
            "time. Sends each updatable pass's type, serial and token to the web service of "
            "its issuer, named in the pass, which learns that the pass is still in use."
        ),
        (),
    ),
)

NETWORK_MODULES: Mapping[str, str] = {
    "osm": OSM_PLACES,
    "weather": WEATHER,
    "transitous": TRANSIT_LIVE,
    "shared_place": GOOGLE_LINKS,
    "pass_updates": PASS_UPDATES,
    "http": TRANSPORT,
    "adapters.nextcloud_dav": ACCOUNT,
}
"""Every core module that can reach the network -> its source, or the account."""


def user_agent() -> str:
    """How Escale names itself to the services it asks, as their terms require."""
    try:
        number = version("escale-core")
    except PackageNotFoundError:
        number = "dev"
    return f"Escale/{number} (+https://github.com/jaegerbobomb/escale)"


class SourceOff(Exception):
    """A request was about to go to a source the user has not turned on."""

    def __init__(self, key: str) -> None:
        super().__init__(f"the online service {key!r} is off")
        self.key = key
