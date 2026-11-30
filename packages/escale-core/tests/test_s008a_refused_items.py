"""S008a/S009a — one item the server refuses does not stop the sync, and the report
says which (seen on S013's APK: "No Nextcloud answers at this address" while the
calendars were listed fine)."""

from __future__ import annotations

import asyncio
import http.server
import threading
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from escale_core.account import Account
from escale_core.adapters.fake_nextcloud import FakeNextcloud
from escale_core.adapters.nextcloud_dav import NextcloudDav
from escale_core.extraction import Document, ExtractedReservation
from escale_core.importer import reservation_from_jsonld
from escale_core.nextcloud import ChangeRefused, Problem
from escale_core.passwords import MemoryPasswords
from escale_core.settings import SettingsFile
from escale_core.store import InMemoryReservationStore
from escale_core.sync import Sync


def stay(ref: str, doc: str) -> ExtractedReservation:
    r = reservation_from_jsonld(
        {
            "@type": "LodgingReservation",
            "reservationNumber": ref,
            "reservationFor": {"@type": "LodgingBusiness", "name": f"Hotel {ref}"},
            "checkinTime": "2026-08-22T15:00:00+02:00",
            "checkoutTime": "2026-08-24T11:00:00+02:00",
        },
        (doc,),
    )
    assert r is not None
    return r


@pytest.fixture
def world(tmp_path: Path) -> dict[str, Any]:
    server = FakeNextcloud(["Personal"])
    account = Account(SettingsFile(tmp_path / "s.json"), MemoryPasswords(True), lambda *_: server)
    assert asyncio.run(account.connect("cloud.example.org", "jane", "pw"))
    asyncio.run(account.choose(account.calendars[0]))
    store = InMemoryReservationStore()
    for doc_id, name, ref in (("good", "good.pdf", "G1"), ("bad", "bad name.pdf", "B1")):
        source = tmp_path / name
        source.write_bytes(b"%PDF " + doc_id.encode())
        document = Document(doc_id, name, "application/pdf")
        asyncio.run(store.add(document, [stay(ref, doc_id)], source))
    return {"server": server, "store": store, "sync": Sync(store, account)}


def test_a_refused_document_does_not_stop_the_sync(world: dict[str, Any]) -> None:
    world["server"].refused.add("bad name.pdf")
    report = asyncio.run(world["sync"].run())
    assert report.sent == 2  # both events went
    assert report.uploaded == 1
    assert report.problem is Problem.REFUSED_CHANGE
    assert report.detail is not None and "bad name.pdf" in report.detail
    # retried at the next sync
    assert [d.id for d, _ in asyncio.run(world["store"].unsent_documents())] == ["bad"]


def test_a_refused_event_does_not_stop_the_others(world: dict[str, Any]) -> None:
    world["server"].refused.add(".ics")  # every event refused
    report = asyncio.run(world["sync"].run())
    assert report.uploaded == 2 and report.sent == 0
    assert report.problem is Problem.REFUSED_CHANGE
    assert report.detail is not None and "2 changes" in report.detail
    assert len(asyncio.run(world["store"].unsent())) == 2  # retried later


class _Refusing(http.server.BaseHTTPRequestHandler):
    def do_PUT(self) -> None:
        self.send_response(400, "Bad Request")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *args: Any) -> None:
        pass


@pytest.fixture
def refusing_server() -> Iterator[str]:
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Refusing)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()


def test_the_adapter_names_what_was_refused(refusing_server: str) -> None:
    server = NextcloudDav(refusing_server, "jane", "pw")
    with pytest.raises(ChangeRefused) as refused:
        asyncio.run(server.put_file("Escale/documents/x/t.pdf", b"%PDF", "application/pdf"))
    assert "t.pdf" in refused.value.detail and "400" in refused.value.detail
