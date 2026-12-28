"""Reservations and documents kept on this device (S014, ADR-0004).

SQLite holds the reservations as kitinerary printed them, plus their document ids; the
files themselves sit next to it as ``documents/<sha256>/<name>`` with a ``meta.json``,
and a booking's pass as ``passes/<type>/<serial>.pkpass`` (KDE Itinerary's layout). It
is a cache of the user's Nextcloud: each reservation remembers its calendar event and
what the calendar last had (S008); each document, whether it is on the server (S009a).
"""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import sqlite3
import threading
from collections.abc import Mapping, Sequence
from pathlib import Path

from escale_core.documents import file_name, meta, payload
from escale_core.extraction import Document, ExtractedReservation
from escale_core.importer import reservation_from_jsonld
from escale_core.pkpass import (
    MIME_TYPE,
    pass_document_id,
    pass_named,
    pass_path,
    wallet_of,
)
from escale_core.store import Outgoing, identity

__all__ = ["SCHEMA_VERSION", "SqliteReservationStore", "default_data_dir", "identity"]

SCHEMA_VERSION = 8

_SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS documents (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    mime_type TEXT NOT NULL,
    uploaded INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS reservations (
    id INTEGER PRIMARY KEY,
    identity TEXT NOT NULL UNIQUE,
    raw TEXT NOT NULL,
    subject_of TEXT NOT NULL,
    uid TEXT,
    href TEXT,
    etag TEXT,
    sent TEXT,
    trip_name TEXT,
    trip_id TEXT
);
CREATE TABLE IF NOT EXISTS doomed_events (href TEXT PRIMARY KEY, etag TEXT);
"""
"""Version 3 (S008b): ``uid``, ``href``, ``etag`` and ``sent`` (the JSON-LD the calendar
has) on each reservation; identities include the travellers. Version 4 (S009a):
``uploaded`` on each document, and ``sent`` holds ``subjectOf`` too. Version 5 (S036a):
``trip_name``, the name the user gave to the booking's trip. Version 6 (S036b):
``trip_id``, the trip the user merged or split it into. Version 7 (S036d):
``doomed_events``, the calendar events to delete at the next sync. Version 8 (S076b):
a booking's ``.pkpass`` moves from ``documents/<sha256>/`` to its pass id."""

_SYNC_COLUMNS = ("uid", "href", "etag", "sent", "trip_name", "trip_id")


def default_data_dir(env: Mapping[str, str] = os.environ) -> Path:
    """``$XDG_DATA_HOME/escale``, or ``~/.local/share/escale``."""
    base = env.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / "escale"


def _migrate(db: sqlite3.Connection) -> None:
    """Bring a database written by an earlier version up to ``SCHEMA_VERSION``."""
    if "uploaded" not in {row[1] for row in db.execute("PRAGMA table_info(documents)")}:
        db.execute("ALTER TABLE documents ADD COLUMN uploaded INTEGER NOT NULL DEFAULT 0")
    columns = {row[1] for row in db.execute("PRAGMA table_info(reservations)")}
    for column in _SYNC_COLUMNS:
        if column not in columns:
            db.execute(f"ALTER TABLE reservations ADD COLUMN {column} TEXT")
    tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if "calendar_events" in tables:  # version 2 (S008a) kept them apart
        db.execute(
            "UPDATE reservations SET (uid, href, etag, sent) = "
            "(SELECT uid, href, etag, sent FROM calendar_events e"
            " WHERE e.identity = reservations.identity)"
            " WHERE identity IN (SELECT identity FROM calendar_events)"
        )
        db.execute("DROP TABLE calendar_events")
    for row_id, raw, subject_of in db.execute(
        "SELECT id, raw, subject_of FROM reservations"
    ).fetchall():
        reservation = reservation_from_jsonld(json.loads(raw), tuple(json.loads(subject_of)))
        if reservation is not None:
            db.execute(
                "UPDATE OR IGNORE reservations SET identity = ? WHERE id = ?",
                (identity(reservation), row_id),
            )


class SqliteReservationStore:
    """``ReservationStore`` in ``<data_dir>/escale.sqlite`` and ``<data_dir>/documents/``.

    Nothing is created on disk before the first read or write.
    """

    def __init__(self, data_dir: Path) -> None:
        self._dir = data_dir
        self._db: sqlite3.Connection | None = None
        self._lock = threading.Lock()

    # --- connection ---

    def _connect(self) -> sqlite3.Connection:
        if self._db is None:
            self._dir.mkdir(parents=True, exist_ok=True)
            db = sqlite3.connect(self._dir / "escale.sqlite", check_same_thread=False)
            db.executescript(_SCHEMA)
            with db:
                row = db.execute("SELECT value FROM meta WHERE key = 'schema_version'").fetchone()
                if row is not None and int(row[0]) < SCHEMA_VERSION:
                    _migrate(db)
                    self._move_passes(db)
                db.execute(
                    "INSERT OR REPLACE INTO meta (key, value) VALUES ('schema_version', ?)",
                    (str(SCHEMA_VERSION),),
                )
            self._db = db
        return self._db

    def _move_passes(self, db: sqlite3.Connection) -> None:
        """Keep each ``.pkpass`` stored under its SHA-256 by its type and serial instead,
        as S076a keeps new ones; its bookings follow, and the server gets it again (its
        old folder there stays, for the devices not moved yet)."""
        moved: dict[str, str] = {}
        for old_id, name in db.execute("SELECT id, name FROM documents").fetchall():
            path = self.document_path(old_id) if pass_named(old_id) is None else None
            named = wallet_of(path) if path is not None and name.endswith(".pkpass") else None
            if path is None or named is None:
                continue
            new_id = pass_document_id(*named)
            kept = self._dir / pass_path(*named)
            kept.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, kept)
            db.execute(
                "INSERT OR IGNORE INTO documents (id, name, mime_type) VALUES (?, ?, ?)",
                (new_id, name, MIME_TYPE),
            )
            db.execute("DELETE FROM documents WHERE id = ?", (old_id,))
            shutil.rmtree(self._dir / "documents" / old_id, ignore_errors=True)
            moved[old_id] = new_id
        if not moved:
            return
        rows = db.execute("SELECT id, raw, subject_of FROM reservations").fetchall()
        for row_id, raw, subject_of in rows:
            ids: list[str] = json.loads(subject_of)
            if not any(d in moved for d in ids):
                continue
            element = json.loads(raw)
            for d in ids:
                if (named := pass_named(moved.get(d, ""))) is not None:
                    element.setdefault("pkpassPassTypeIdentifier", named[0])
                    element.setdefault("pkpassSerialNumber", named[1])
            followed = list(dict.fromkeys(moved.get(d, d) for d in ids))
            db.execute(
                "UPDATE reservations SET raw = ?, subject_of = ? WHERE id = ?",
                (json.dumps(element), json.dumps(followed), row_id),
            )

    def close(self) -> None:
        if self._db is not None:
            self._db.close()
            self._db = None

    def schema_version(self) -> int:
        with self._lock:
            row = (
                self._connect()
                .execute("SELECT value FROM meta WHERE key = 'schema_version'")
                .fetchone()
            )
        return int(row[0])

    # --- documents on disk ---

    def document_path(self, document_id: str) -> Path | None:
        """The stored copy of a document, if there is one."""
        named = pass_named(document_id)
        if named is not None:
            kept = self._dir / pass_path(*named)
            return kept if kept.is_file() else None
        folder = self._dir / "documents" / document_id
        meta = folder / "meta.json"
        if not meta.is_file():
            return None
        name = json.loads(meta.read_text(encoding="utf-8")).get("name")
        path = folder / str(name)
        return path if path.is_file() else None

    def _keep_file(self, document: Document, source: Path | bytes) -> bool:
        """Keep the file; ``True`` when a pass was replaced by another version."""
        named = pass_named(document.id)
        if named is not None:
            content = source if isinstance(source, bytes) else source.read_bytes()
            kept = self._dir / pass_path(*named)
            if kept.is_file() and kept.read_bytes() == content:
                return False
            kept.parent.mkdir(parents=True, exist_ok=True)
            partial = kept.with_suffix(".part")
            partial.write_bytes(content)
            renewed = kept.is_file()
            partial.replace(kept)
            return renewed
        folder = self._dir / "documents" / document.id
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / file_name(document)
        if not target.exists():
            if isinstance(source, bytes):
                target.write_bytes(source)
            else:
                shutil.copyfile(source, target)
        described = json.dumps(meta(document), indent=2)
        (folder / "meta.json").write_text(described, encoding="utf-8")
        return False

    # --- reservations ---

    def _add(
        self,
        document: Document | None,
        reservations: Sequence[ExtractedReservation],
        source: Path | None,
    ) -> None:
        with self._lock:
            db = self._connect()
            renewed = False
            if document is not None and source is not None and source.is_file():
                renewed = self._keep_file(document, source)
            with db:
                if document is not None:
                    db.execute(
                        "INSERT OR IGNORE INTO documents (id, name, mime_type) VALUES (?, ?, ?)",
                        (document.id, document.name, document.mime_type),
                    )
                if document is not None and renewed:  # the server gets the newer pass
                    db.execute(
                        "UPDATE documents SET name = ?, uploaded = 0 WHERE id = ?",
                        (document.name, document.id),
                    )
                for reservation in reservations:
                    key = identity(reservation)
                    row = db.execute(
                        "SELECT subject_of FROM reservations WHERE identity = ?", (key,)
                    ).fetchone()
                    if row is None:
                        db.execute(
                            "INSERT INTO reservations (identity, raw, subject_of) VALUES (?, ?, ?)",
                            (
                                key,
                                json.dumps(dict(reservation.raw)),
                                json.dumps(reservation.subject_of),
                            ),
                        )
                        continue
                    subject_of: list[str] = json.loads(row[0])
                    added = [d for d in reservation.subject_of if d not in subject_of]
                    if added:
                        db.execute(
                            "UPDATE reservations SET subject_of = ? WHERE identity = ?",
                            (json.dumps(subject_of + added), key),
                        )

    @staticmethod
    def _reservation(raw: str, subject_of: str) -> ExtractedReservation | None:
        return reservation_from_jsonld(json.loads(raw), tuple(json.loads(subject_of)))

    def _reservations(self) -> tuple[ExtractedReservation, ...]:
        with self._lock:
            rows = (
                self._connect()
                .execute("SELECT raw, subject_of FROM reservations ORDER BY id")
                .fetchall()
            )
        found = (self._reservation(raw, subject_of) for raw, subject_of in rows)
        return tuple(r for r in found if r is not None)

    def _documents(self) -> tuple[Document, ...]:
        with self._lock:
            rows = (
                self._connect()
                .execute("SELECT id, name, mime_type FROM documents ORDER BY rowid")
                .fetchall()
            )
        return tuple(Document(id=i, name=n, mime_type=m) for i, n, m in rows)

    def _replace(self, old: ExtractedReservation, new: ExtractedReservation) -> None:
        with self._lock:
            db = self._connect()
            with db:
                db.execute(
                    "UPDATE reservations SET identity = ?, raw = ? WHERE identity = ?",
                    (identity(new), json.dumps(dict(new.raw)), identity(old)),
                )

    # --- calendar sync (S008) ---

    @staticmethod
    def _pending(raw: str, subject_of: str, sent: str | None) -> bool:
        """The calendar does not have the reservation as it is here."""
        return sent is None or json.loads(sent) != payload(json.loads(raw), json.loads(subject_of))

    def _unsent(self) -> tuple[Outgoing, ...]:
        with self._lock:
            db = self._connect()
            rows = [
                (raw, subject_of, uid, href, etag, trip, trip_id)
                for raw, subject_of, uid, href, etag, sent, trip, trip_id in db.execute(
                    "SELECT raw, subject_of, uid, href, etag, sent, trip_name, trip_id"
                    " FROM reservations ORDER BY id"
                )
                if self._pending(raw, subject_of, sent)
            ]
            batches = {
                uid: db.execute(
                    "SELECT raw, subject_of FROM reservations WHERE uid = ? ORDER BY id", (uid,)
                ).fetchall()
                for uid in {row[2] for row in rows if row[2] is not None}
            }
        found: list[Outgoing] = []
        seen: set[str] = set()
        for raw, subject_of, uid, href, etag, trip, trip_id in rows:
            reservation = self._reservation(raw, subject_of)
            if reservation is None or (uid is not None and uid in seen):
                continue
            if uid is None:
                found.append(
                    Outgoing(reservation, batch=(reservation,), trip=trip, trip_id=trip_id)
                )
                continue
            seen.add(uid)
            batch = tuple(b for b in (self._reservation(r, s) for r, s in batches[uid]) if b)
            found.append(Outgoing(reservation, uid, href, etag, batch, trip, trip_id))
        return tuple(found)

    def _sent(
        self, batch: Sequence[ExtractedReservation], uid: str, href: str, etag: str | None
    ) -> None:
        with self._lock:
            db = self._connect()
            with db:
                for r in batch:
                    db.execute(
                        "UPDATE reservations SET uid = ?, href = ?, etag = ?, sent = ?"
                        " WHERE identity = ?",
                        (uid, href, etag, json.dumps(payload(r.raw, r.subject_of)), identity(r)),
                    )

    def _trip_names(self) -> dict[str, str]:
        with self._lock:
            rows = (
                self._connect()
                .execute("SELECT identity, trip_name FROM reservations WHERE trip_name IS NOT NULL")
                .fetchall()
            )
        return {key: name for key, name in rows}

    async def trip_names(self) -> dict[str, str]:
        return await asyncio.to_thread(self._trip_names)

    def _name_trip(self, reservations: Sequence[ExtractedReservation], name: str) -> None:
        with self._lock:
            db = self._connect()
            with db:
                for r in reservations:
                    db.execute(
                        "UPDATE reservations SET trip_name = ?, sent = NULL WHERE identity = ?",
                        (name.strip() or None, identity(r)),
                    )

    async def name_trip(self, reservations: Sequence[ExtractedReservation], name: str) -> None:
        await asyncio.to_thread(self._name_trip, reservations, name)

    def _trip_ids(self) -> dict[str, str]:
        with self._lock:
            rows = (
                self._connect()
                .execute("SELECT identity, trip_id FROM reservations WHERE trip_id IS NOT NULL")
                .fetchall()
            )
        return {key: trip_id for key, trip_id in rows}

    async def trip_ids(self) -> dict[str, str]:
        return await asyncio.to_thread(self._trip_ids)

    def _delete(self, reservations: Sequence[ExtractedReservation]) -> None:
        with self._lock:
            db = self._connect()
            with db:
                for r in reservations:
                    key = identity(r)
                    row = db.execute(
                        "SELECT href, etag FROM reservations WHERE identity = ?", (key,)
                    ).fetchone()
                    db.execute("DELETE FROM reservations WHERE identity = ?", (key,))
                    if row is None or row[0] is None:
                        continue
                    href, etag = row
                    kept = db.execute(
                        "UPDATE reservations SET sent = NULL WHERE href = ?", (href,)
                    ).rowcount
                    if not kept:
                        db.execute(
                            "INSERT OR REPLACE INTO doomed_events (href, etag) VALUES (?, ?)",
                            (href, etag),
                        )

    async def delete(self, reservations: Sequence[ExtractedReservation]) -> None:
        await asyncio.to_thread(self._delete, reservations)

    def _doomed_events(self) -> dict[str, str | None]:
        with self._lock:
            rows = self._connect().execute("SELECT href, etag FROM doomed_events").fetchall()
        return {href: etag for href, etag in rows}

    async def doomed_events(self) -> dict[str, str | None]:
        return await asyncio.to_thread(self._doomed_events)

    def _event_deleted(self, href: str) -> None:
        with self._lock:
            db = self._connect()
            with db:
                db.execute("DELETE FROM doomed_events WHERE href = ?", (href,))

    async def event_deleted(self, href: str) -> None:
        await asyncio.to_thread(self._event_deleted, href)

    def _pin_trip(self, reservations: Sequence[ExtractedReservation], trip_id: str | None) -> None:
        with self._lock:
            db = self._connect()
            with db:
                for r in reservations:
                    db.execute(
                        "UPDATE reservations SET trip_id = ?, sent = NULL WHERE identity = ?",
                        (trip_id or None, identity(r)),
                    )

    async def pin_trip(
        self, reservations: Sequence[ExtractedReservation], trip_id: str | None
    ) -> None:
        await asyncio.to_thread(self._pin_trip, reservations, trip_id)

    def _received(
        self,
        uid: str,
        href: str,
        etag: str | None,
        batch: Sequence[ExtractedReservation],
        force: bool,
        trip: str | None = None,
        trip_id: str | None = None,
    ) -> bool:
        keys = [identity(r) for r in batch]
        marks = ",".join("?" * len(keys))
        with self._lock:
            db = self._connect()
            with db:
                mine = db.execute(
                    "SELECT identity, raw, subject_of, uid, sent FROM reservations"
                    f" WHERE href = ? OR identity IN ({marks})",
                    (href, *keys),
                ).fetchall()
                waiting = (u is not None and self._pending(r, s, sent) for _, r, s, u, sent in mine)
                if not force and any(waiting):
                    return False
                documents = {key: json.loads(subject_of) for key, _, subject_of, _, _ in mine}
                db.execute("DELETE FROM reservations WHERE href = ?", (href,))
                for key, r in zip(keys, batch, strict=True):
                    kept: list[str] = documents.get(key, [])
                    both = kept + [d for d in r.subject_of if d not in kept]
                    db.execute(
                        "INSERT OR REPLACE INTO reservations"
                        " (identity, raw, subject_of, uid, href, etag, sent, trip_name, trip_id)"
                        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (
                            key,
                            json.dumps(dict(r.raw)),
                            json.dumps(both),
                            uid,
                            href,
                            etag,
                            json.dumps(payload(r.raw, r.subject_of)),
                            trip,
                            trip_id,
                        ),
                    )
        return True

    def _removed(self, href: str, force: bool) -> bool:
        with self._lock:
            db = self._connect()
            with db:
                rows = db.execute(
                    "SELECT raw, subject_of, sent FROM reservations WHERE href = ?", (href,)
                ).fetchall()
                if not force and any(self._pending(*row) for row in rows):
                    return False
                db.execute("DELETE FROM reservations WHERE href = ?", (href,))
        return True

    def _events(self) -> dict[str, str | None]:
        with self._lock:
            rows = (
                self._connect()
                .execute("SELECT DISTINCT href, etag FROM reservations WHERE href IS NOT NULL")
                .fetchall()
            )
        return {href: etag for href, etag in rows}

    def _token(self, calendar: str) -> str | None:
        with self._lock:
            row = (
                self._connect()
                .execute("SELECT value FROM meta WHERE key = ?", (f"token {calendar}",))
                .fetchone()
            )
        return str(row[0]) if row else None

    def _set_token(self, calendar: str, token: str | None) -> None:
        with self._lock:
            db = self._connect()
            with db:
                if token is None:
                    db.execute("DELETE FROM meta WHERE key = ?", (f"token {calendar}",))
                else:
                    db.execute(
                        "INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)",
                        (f"token {calendar}", token),
                    )

    # --- documents (S009a) ---

    def _unsent_documents(self) -> tuple[tuple[Document, Path], ...]:
        with self._lock:
            rows = (
                self._connect()
                .execute("SELECT id, name, mime_type FROM documents WHERE uploaded = 0")
                .fetchall()
            )
        found = ((Document(i, n, m), self.document_path(i)) for i, n, m in rows)
        return tuple((d, path) for d, path in found if path is not None)

    def _document_sent(self, document_id: str) -> None:
        with self._lock:
            db = self._connect()
            with db:
                db.execute("UPDATE documents SET uploaded = 1 WHERE id = ?", (document_id,))

    def _keep_document(self, document: Document, content: bytes) -> None:
        with self._lock:
            db = self._connect()
            self._keep_file(document, content)
            with db:
                db.execute(
                    "INSERT OR IGNORE INTO documents (id, name, mime_type) VALUES (?, ?, ?)",
                    (document.id, document.name, document.mime_type),
                )
                db.execute("UPDATE documents SET uploaded = 1 WHERE id = ?", (document.id,))

    def _renew_pass(self, document_id: str, content: bytes) -> None:
        named = pass_named(document_id)
        if named is None:
            return
        with self._lock:
            db = self._connect()
            row = db.execute(
                "SELECT name, mime_type FROM documents WHERE id = ?", (document_id,)
            ).fetchone()
            if row is None:
                return
            self._keep_file(Document(document_id, row[0], row[1]), content)
            with db:
                db.execute("UPDATE documents SET uploaded = 0 WHERE id = ?", (document_id,))

    def _forget_document(self, document_id: str) -> None:
        named = pass_named(document_id)
        with self._lock:
            if named is not None:
                (self._dir / pass_path(*named)).unlink(missing_ok=True)
                return
            shutil.rmtree(self._dir / "documents" / document_id, ignore_errors=True)

    # --- ReservationStore ---

    async def add(
        self,
        document: Document | None,
        reservations: Sequence[ExtractedReservation],
        source: Path | None = None,
    ) -> None:
        await asyncio.to_thread(self._add, document, reservations, source)

    async def reservations(self) -> tuple[ExtractedReservation, ...]:
        return await asyncio.to_thread(self._reservations)

    async def documents(self) -> tuple[Document, ...]:
        return await asyncio.to_thread(self._documents)

    async def replace(self, old: ExtractedReservation, new: ExtractedReservation) -> None:
        await asyncio.to_thread(self._replace, old, new)

    async def unsent(self) -> tuple[Outgoing, ...]:
        return await asyncio.to_thread(self._unsent)

    def _resend_all(self) -> None:
        with self._lock:
            db = self._connect()
            with db:
                db.execute("UPDATE reservations SET sent = NULL")

    async def resend_all(self) -> None:
        await asyncio.to_thread(self._resend_all)

    def _resend(self, keys: list[str]) -> None:
        with self._lock:
            db = self._connect()
            with db:
                db.executemany(
                    "UPDATE reservations SET sent = NULL WHERE identity = ?", [(k,) for k in keys]
                )

    async def resend(self, reservations: Sequence[ExtractedReservation]) -> None:
        await asyncio.to_thread(self._resend, [identity(r) for r in reservations])

    def _relocate(self, calendar: str) -> int:
        with self._lock:
            db = self._connect()
            with db:
                cursor = db.execute(
                    "UPDATE reservations SET href = NULL, etag = NULL, sent = NULL"
                    " WHERE href IS NOT NULL AND substr(href, 1, ?) != ?",
                    (len(calendar), calendar),
                )
                return cursor.rowcount

    async def relocate(self, calendar: str) -> int:
        return await asyncio.to_thread(self._relocate, calendar)

    async def sent(
        self, batch: Sequence[ExtractedReservation], uid: str, href: str, etag: str | None
    ) -> None:
        await asyncio.to_thread(self._sent, batch, uid, href, etag)

    async def received(
        self,
        uid: str,
        href: str,
        etag: str | None,
        batch: Sequence[ExtractedReservation],
        force: bool = False,
        trip: str | None = None,
        trip_id: str | None = None,
    ) -> bool:
        return await asyncio.to_thread(self._received, uid, href, etag, batch, force, trip, trip_id)

    async def removed(self, href: str, force: bool = False) -> bool:
        return await asyncio.to_thread(self._removed, href, force)

    async def events(self) -> dict[str, str | None]:
        return await asyncio.to_thread(self._events)

    async def calendar_token(self, calendar: str) -> str | None:
        return await asyncio.to_thread(self._token, calendar)

    async def set_calendar_token(self, calendar: str, token: str | None) -> None:
        await asyncio.to_thread(self._set_token, calendar, token)

    async def unsent_documents(self) -> tuple[tuple[Document, Path], ...]:
        return await asyncio.to_thread(self._unsent_documents)

    async def document_sent(self, document_id: str) -> None:
        await asyncio.to_thread(self._document_sent, document_id)

    async def keep_document(self, document: Document, content: bytes) -> None:
        await asyncio.to_thread(self._keep_document, document, content)

    async def forget_document(self, document_id: str) -> None:
        await asyncio.to_thread(self._forget_document, document_id)

    async def renew_pass(self, document_id: str, content: bytes) -> None:
        await asyncio.to_thread(self._renew_pass, document_id, content)
