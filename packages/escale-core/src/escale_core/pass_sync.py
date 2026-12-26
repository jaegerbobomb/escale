"""Rail cards on the user's Nextcloud: ``Escale/programs/<id>.json`` (S055b, ADR-0012).

Each card is the same JSON as on the device, one file each, named as KDE Itinerary
names them in its export (``custom/org.kde.itinerary/programs/<id>``). A run compares
three states: the device's cards, the server's, and what both held after the last run
(a fingerprint per id, kept on the device). From them it tells a card added from one
removed on the other side, and a change from no change. When both sides changed the
same card, the server's version wins, as for the calendar (ADR-0004).
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from typing import Any

from escale_core.nextcloud import FOLDER as ROOT
from escale_core.nextcloud import ChangeRefused, NextcloudServer, has_files
from escale_core.passes import Pass, PassBook, pass_from_jsonld

FOLDER = f"{ROOT}/programs"
SUFFIX = ".json"
CONTENT_TYPE = "application/json"


def fingerprint(raw: Mapping[str, Any]) -> str:
    """The same card gives the same fingerprint, however its file is laid out."""
    canonical = json.dumps(dict(raw), sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canonical.encode()).hexdigest()


def _encoded(card: Pass) -> bytes:
    return json.dumps(dict(card.raw), indent=2, ensure_ascii=False).encode()


def _decoded(pass_id: str, content: bytes | None) -> Pass | None:
    if content is None:
        return None
    try:
        element = json.loads(content)
    except ValueError:
        return None
    card = pass_from_jsonld(element, pass_id) if isinstance(element, dict) else None
    return card if card is not None and card.id == pass_id else None


class PassSync:
    def __init__(self, book: PassBook) -> None:
        self._book = book

    async def _remote(self, server: NextcloudServer) -> dict[str, Pass]:
        found: dict[str, Pass] = {}
        for name in await server.list_files(FOLDER):
            if not name.endswith(SUFFIX):
                continue
            pass_id = name[: -len(SUFFIX)]
            card = _decoded(pass_id, await server.get_file(f"{FOLDER}/{name}"))
            if card is not None:  # a file Escale cannot read is left alone
                found[pass_id] = card
        return found

    async def run(self, server: NextcloudServer) -> int:
        """Bring the device and the server in step; how many cards were sent, received
        or removed. A network error stops the run (the caller reports it); a write
        the server refuses leaves that card for the next run."""
        if not has_files(server):  # S095a: the cards stay on the device
            return 0
        book = self._book
        local = {c.id: c for c in book.all()}
        remote = await self._remote(server)
        before = book.synced()
        after: dict[str, str] = {}
        changes = 0
        for pass_id in sorted(set(local) | set(remote)):
            here, there = local.get(pass_id), remote.get(pass_id)
            known = before.get(pass_id)
            path = f"{FOLDER}/{pass_id}{SUFFIX}"
            try:
                if here is not None and there is not None:
                    if fingerprint(there.raw) != known:  # changed on the server: it wins
                        if fingerprint(here.raw) != fingerprint(there.raw):
                            book.write(there)
                            changes += 1
                    elif fingerprint(here.raw) != known:  # changed here only
                        await server.replace_file(path, _encoded(here), CONTENT_TYPE)
                        changes += 1
                        there = here
                    after[pass_id] = fingerprint(there.raw)
                elif here is not None:
                    if known is not None:  # removed on another device
                        book.remove(pass_id)
                    else:  # new here
                        await server.replace_file(path, _encoded(here), CONTENT_TYPE)
                        after[pass_id] = fingerprint(here.raw)
                    changes += 1
                elif there is not None:
                    if known is not None and fingerprint(there.raw) == known:
                        await server.delete_file(path)  # removed here
                    else:  # new there, or changed there after it was removed here
                        book.write(there)
                        after[pass_id] = fingerprint(there.raw)
                    changes += 1
            except ChangeRefused:
                if known is not None:
                    after[pass_id] = known  # tried again next run
        book.save_synced(after)
        return changes
