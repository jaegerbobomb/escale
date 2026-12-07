"""Newer versions of a booking's pass, from its issuer (S045a).

A pass is updatable when its ``pass.json`` names a web service and a token
(``pkpass.updatable``, S076a). Apple's protocol: ``GET <webServiceURL>/v1/passes/
<passTypeIdentifier>/<serialNumber>`` with ``Authorization: ApplePass <token>`` and
``If-Modified-Since``; ``304`` when unchanged, ``200`` and a whole new ``.pkpass``
otherwise, imported as S076a imports a newer version. A source of S039, off until the
user turns it on: the request tells the issuer that the pass is still in use. The host
is the issuer's own, named in the pass, so the source lists none; only HTTPS is asked,
as the token goes with the request.
"""

from __future__ import annotations

import asyncio
import shutil
import tempfile
from collections.abc import Callable, Iterable
from datetime import UTC, datetime
from email.utils import format_datetime
from pathlib import Path
from typing import TYPE_CHECKING

from escale_core import http
from escale_core.pkpass import pass_named, read_pass, updatable
from escale_core.sources import PASS_UPDATES, SourceOff, user_agent

if TYPE_CHECKING:
    from escale_core.extraction import ExtractedReservation
    from escale_core.importer import Importer
    from escale_core.store import ReservationStore

Fetch = Callable[[str, dict[str, str]], http.File]

REFUSED = "the issuer refused the pass's token"
OFFLINE = "no network at the last refresh"
OTHER_PASS = "the issuer sent another pass"
UNREADABLE = "Escale could not read the newer pass"


def request(path: Path) -> tuple[str, dict[str, str]] | None:
    """The URL and headers that ask the issuer for a newer version of the pass kept at
    ``path``; ``None`` when it is not updatable, or its web service is not HTTPS."""
    found = read_pass(path)
    if found is None or not updatable(path):
        return None
    service = str(found["webServiceURL"]).strip().rstrip("/")
    if not service.lower().startswith("https://"):
        return None
    kind, serial = str(found["passTypeIdentifier"]), str(found["serialNumber"])
    kept = datetime.fromtimestamp(path.stat().st_mtime, UTC)
    headers = {
        "Authorization": f"ApplePass {str(found['authenticationToken']).strip()}",
        "If-Modified-Since": format_datetime(kept, usegmt=True),
        "User-Agent": user_agent(),
    }
    return f"{service}/v1/passes/{kind}/{serial}", headers


class PassUpdates:
    """Asks the issuers of the passes of some bookings for their newer versions."""

    def __init__(
        self,
        store: ReservationStore,
        importer: Importer,
        enabled: Callable[[], bool],
        fetch: Fetch = http.get_file,
    ) -> None:
        self._store = store
        self._importer = importer
        self._enabled = enabled
        self._fetch = fetch
        self.problems: dict[str, str] = {}
        """Why the last ask of a pass failed, by document id; gone once one works."""

    def on(self) -> bool:
        return self._enabled()

    def updatable(self, r: ExtractedReservation) -> str | None:
        """The id of the booking's pass when its issuer can send newer versions."""
        for document_id in r.subject_of:
            path = self._store.document_path(document_id)
            if pass_named(document_id) is not None and path is not None and request(path):
                return document_id
        return None

    async def update(self, reservations: Iterable[ExtractedReservation]) -> bool:
        """Ask for the passes of ``reservations``; ``True`` when a newer one came and
        its bookings took the new values. Nothing is sent while the source is off."""
        if not self._enabled():
            raise SourceOff(PASS_UPDATES)
        ids = dict.fromkeys(i for i in map(self.updatable, reservations) if i is not None)
        changed = False
        for document_id in ids:
            changed = await self._ask(document_id) or changed
        return changed

    async def _ask(self, document_id: str) -> bool:
        path = self._store.document_path(document_id)
        asked = request(path) if path is not None else None
        if asked is None:
            return False
        try:
            answer = await asyncio.to_thread(self._fetch, *asked)
        except OSError:
            self.problems[document_id] = OFFLINE
            return False
        if answer.status == 304:
            self.problems.pop(document_id, None)
            return False
        if answer.status in (401, 403):
            self.problems[document_id] = REFUSED
            return False
        if answer.status != 200:
            self.problems[document_id] = f"the issuer answered {answer.status}"
            return False
        problem = await self._import(document_id, answer.content)
        if problem is not None:
            self.problems[document_id] = problem
            return False
        self.problems.pop(document_id, None)
        return True

    async def _import(self, document_id: str, content: bytes) -> str | None:
        """The newer pass, imported as S076a imports one; why not, if it is not."""
        named = pass_named(document_id)
        assert named is not None
        folder = Path(tempfile.mkdtemp(prefix="escale-pass-"))
        path = folder / f"{named[1]}.pkpass"  # kept: a store may keep this file (S004)
        path.write_bytes(content)
        result = await self._importer.preview(path)
        if result.document is None or result.document.id != document_id:
            shutil.rmtree(folder, ignore_errors=True)
            return OTHER_PASS if read_pass(content) is not None else UNREADABLE
        if result.error is not None or not result.reservations:
            shutil.rmtree(folder, ignore_errors=True)
            return UNREADABLE
        await self._importer.confirm(result)
        return None
