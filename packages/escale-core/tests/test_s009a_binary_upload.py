"""S009a — a real PDF is uploaded as bytes, never read as text.

Seen with S013's APK after an .itinerary import: "UnicodeDecodeError: 'utf-8' codec
can't decode byte 0xe2 in position 10". A PDF's second line is a comment of binary
bytes (``%\\xe2\\xe3\\xcf\\xd3``); caldav 3.7 decodes every request body as UTF-8 to log
it, even with debug logging off, so the upload failed before reaching the network.
"""

from __future__ import annotations

import asyncio

import pytest

from escale_core.adapters.nextcloud_dav import NextcloudDav
from escale_core.nextcloud import ServerUnreachable

REAL_PDF = b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n1 0 obj\n<< /Type /Catalog >>\nendobj\n"


def test_a_binary_pdf_reaches_the_network() -> None:
    # nothing listens on port 9: the upload must fail on the connection, not before
    server = NextcloudDav("http://127.0.0.1:9", "jane", "pw")
    with pytest.raises(ServerUnreachable):
        asyncio.run(server.put_file("Escale/documents/x/t.pdf", REAL_PDF, "application/pdf"))
