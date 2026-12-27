"""A ticket read by the user's Nextcloud (S096).

The Nextcloud app "Automated kitinerary parsing" (``workflow_kitinerary``) runs
``kitinerary-extractor`` on a file put in a folder its flow watches, and writes what it
finds to a calendar as events named after the file, the JSON-LD in
``X-KDE-KITINERARY-RESERVATION``. Escale puts the file in ``Escale/Reader``, reads
those events back, then deletes them and the file: the bookings are imported as any
other, and Escale writes its own events for them.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from escale_core.adapters.kitinerary_cli import ExtractorError, ExtractorNotFoundError
from escale_core.i18n import tr
from escale_core.ical_mapping import entries_in
from escale_core.nextcloud import FOLDER, NextcloudError, NextcloudServer, has_files

READER = f"{FOLDER}/Reader"
"""The folder the user's flow watches (the doc says how to set it)."""


class NextcloudReader:
    """An extractor (the importer's ``Extractor``) that asks the Nextcloud."""

    def __init__(
        self,
        server: Callable[[], NextcloudServer | None],
        waits: Sequence[float] = (0, 2, 5),
    ) -> None:
        self._server = server
        self.waits = waits
        """Seconds before each look: the app reads during the upload, as tried with
        version 1.9.1; later looks are for a slower server."""

    async def extract(self, path: Path) -> list[dict[str, Any]]:
        server = self._server()
        if server is None or not has_files(server):
            raise ExtractorNotFoundError("no Nextcloud to read the ticket")
        content = path.read_bytes()
        name = hashlib.sha256(content).hexdigest()[:16] + path.suffix.lower()
        try:
            if not await server.folder_exists(READER):
                await server.create_folder(READER)
            where = f"{READER}/{name}"
            await server.delete_file(where)  # an earlier try's
            await server.put_file(where, content, "application/octet-stream")
            found: list[dict[str, Any]] = []
            for wait in self.waits:
                await asyncio.sleep(wait)
                found = await self._read_back(server, name)
                if found:
                    break
            await server.delete_file(where)
        except NextcloudError as e:
            raise ExtractorError(
                tr("your Nextcloud could not be asked: {reason}").format(reason=e)
            ) from None
        return found

    @staticmethod
    async def _read_back(server: NextcloudServer, name: str) -> list[dict[str, Any]]:
        """The bookings of the events named after ``name``, which are then deleted."""
        found: dict[str, dict[str, Any]] = {}
        for calendar in await server.calendars():
            listed = await server.changes(calendar.url, None)
            for event in listed.changed:
                if not event.href.rsplit("/", 1)[-1].startswith(name):
                    continue
                for entry in entries_in(event.ics):
                    for r in entry.reservations:
                        found.setdefault(json.dumps(r.raw, sort_keys=True), dict(r.raw))
                await server.delete_event(event.href, event.etag)
        return list(found.values())
