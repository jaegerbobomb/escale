"""The CalDAV adapter against a real server that is not a Nextcloud (S095a).

Skipped without ``ESCALE_CALDAV_URL``; the CI's ``caldav`` job runs a Radicale and sets
``ESCALE_REQUIRE_CALDAV=1``, so a missing server fails instead of skipping.
"""

from __future__ import annotations

import asyncio
import os

import pytest

from escale_core.adapters.nextcloud_dav import CalDav
from escale_core.ical_mapping import entries_in, new_entry, to_ics
from escale_core.importer import reservation_from_jsonld
from escale_core.nextcloud import (
    EventChanged,
    connect,
    create_trips_calendar,
    event_href,
    has_files,
)

URL = os.environ.get("ESCALE_CALDAV_URL", "")
if not URL:
    if os.environ.get("ESCALE_REQUIRE_CALDAV") == "1":
        raise RuntimeError("ESCALE_CALDAV_URL is not set")
    pytest.skip("no CalDAV server to test against", allow_module_level=True)
LOGIN, PASSWORD = "jane", "escale-test-pw"


def test_connect_lists_calendars_and_asks_no_folder() -> None:
    server = CalDav(URL, LOGIN, PASSWORD)
    asyncio.run(create_trips_calendar(server))
    connection = asyncio.run(connect(server))
    assert connection.problem is None and not has_files(server)
    assert "Trips" in [c.name for c in connection.calendars]


def test_an_event_written_read_and_changed() -> None:
    server = CalDav(URL, LOGIN, PASSWORD)
    trips = asyncio.run(create_trips_calendar(server))
    hotel = reservation_from_jsonld(
        {
            "@type": "LodgingReservation",
            "reservationNumber": "ESC-H1",
            "checkinTime": "2026-07-08T15:00:00+01:00",
            "checkoutTime": "2026-07-10T11:00:00+01:00",
            "reservationFor": {"@type": "LodgingBusiness", "name": "Hotel A"},
        },
        (),
    )
    assert hotel is not None
    entry = new_entry([hotel])
    href = event_href(trips.url, entry.uid)
    first = asyncio.run(server.put_event(href, to_ics([entry]), None))
    assert first
    with pytest.raises(EventChanged):
        asyncio.run(server.put_event(href, to_ics([entry]), None))
    current = asyncio.run(server.get_event(href))
    assert current is not None
    [kept] = entries_in(current.ics)
    assert dict(kept.reservations[0].raw) == dict(hotel.raw)
    changes = asyncio.run(server.changes(trips.url, None))
    assert any(e.href.endswith(href.rsplit("/", 1)[-1]) for e in changes.changed)
    asyncio.run(server.delete_event(href, current.etag))
    assert asyncio.run(server.get_event(href)) is None
