"""S096 against a real Nextcloud with "Automated kitinerary parsing" and its flow on
``Escale/Reader``. Skipped without ``ESCALE_READER_URL``; the CI's ``nextcloud-reader``
job sets the server up and ``ESCALE_REQUIRE_READER=1``, so a missing one fails."""

from __future__ import annotations

import asyncio
import os
from pathlib import Path

import pytest

from escale_core.adapters.nextcloud_dav import NextcloudDav
from escale_core.importer import extract
from escale_core.nextcloud_reader import READER, NextcloudReader

URL = os.environ.get("ESCALE_READER_URL", "")
if not URL:
    if os.environ.get("ESCALE_REQUIRE_READER") == "1":
        raise RuntimeError("ESCALE_READER_URL is not set")
    pytest.skip("no Nextcloud with the kitinerary app to test against", allow_module_level=True)
LOGIN = os.environ.get("ESCALE_READER_LOGIN", "admin")
PASSWORD = os.environ.get("ESCALE_READER_PASSWORD", "")
DATA = Path(__file__).parent / "data"


def test_a_boarding_pass_read_by_nextcloud() -> None:
    server = NextcloudDav(URL, LOGIN, PASSWORD)
    result = asyncio.run(extract(DATA / "iata-bcbp-demo.pdf", NextcloudReader(lambda: server)))
    [flight] = result.reservations
    assert flight.raw["reservationFor"]["flightNumber"] == "1996"
    assert not asyncio.run(server.list_files(READER)), "the file is deleted"


def test_a_file_without_a_ticket() -> None:
    server = NextcloudDav(URL, LOGIN, PASSWORD)
    reader = NextcloudReader(lambda: server, waits=(0, 1))
    assert asyncio.run(extract(DATA / "no-reservation.pdf", reader)).nothing_recognised
