"""Files a phone cannot read, kept until a Linux Escale imports them (S025c, ADR-0003).

A ticket PDF or an e-mail shared to Escale on a phone is copied to the device's inbox
folder, then put in the user's Nextcloud as ``Escale/inbox/<file name>``: a plain
folder, so the files can also be opened there by hand. A Linux Escale lists that folder
at each sync and imports a file when the user asks; once its booking is saved, the file
is removed. A file deleted from the server, whoever deleted it, leaves every device's
inbox at its next sync.

The device keeps, in ``inbox.json``, each file's state: ``local`` (not sent yet),
``sent``, ``remote`` (known from the server's listing, no copy here unless fetched) or
``removed`` (to delete from the server at the next sync).
"""

from __future__ import annotations

import hashlib
import json
import mimetypes
import shutil
from dataclasses import dataclass
from pathlib import Path

from escale_core.nextcloud import FOLDER as ROOT
from escale_core.nextcloud import ChangeRefused, NextcloudServer, has_files

FOLDER = f"{ROOT}/inbox"
_STATE = "inbox.json"
_LOCAL, _SENT, _REMOTE, _REMOVED = "local", "sent", "remote", "removed"


@dataclass(frozen=True)
class InboxItem:
    name: str
    path: Path | None
    """The copy on this device, if any."""
    sent: bool
    """On the Nextcloud."""


def _plain(name: str) -> bool:
    """A name that is one file in the folder: no path, not hidden."""
    return bool(name) and Path(name).name == name and not name.startswith(".")


def _numbered(name: str, taken: set[str]) -> str:
    """``name``, or ``stem (2).suffix``, ``(3)``… the first one not in ``taken``."""
    path, n = Path(name), 1
    while name in taken:
        n += 1
        name = f"{path.stem} ({n}){path.suffix}"
    return name


class Inbox:
    def __init__(self, folder: Path) -> None:
        self._folder = folder
        try:
            found = json.loads((folder / _STATE).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            found = {}
        self._state: dict[str, str] = (
            {k: v for k, v in found.items() if isinstance(v, str) and _plain(k)}
            if isinstance(found, dict)
            else {}
        )

    def _save(self) -> None:
        self._folder.mkdir(parents=True, exist_ok=True)
        part = self._folder / f"{_STATE}.part"
        part.write_text(json.dumps(self._state, indent=2, sort_keys=True), encoding="utf-8")
        part.replace(self._folder / _STATE)

    def _copy(self, name: str) -> Path | None:
        path = self._folder / name
        return path if _plain(name) and path.is_file() else None

    def items(self) -> list[InboxItem]:
        return [
            InboxItem(name, self._copy(name), state != _LOCAL)
            for name, state in sorted(self._state.items())
            if state != _REMOVED
        ]

    def add(self, source: Path) -> InboxItem:
        """Keep a copy of ``source``; the same content twice is kept once."""
        content = source.read_bytes()
        digest = hashlib.sha256(content).hexdigest()
        for item in self.items():
            if (
                item.path is not None
                and hashlib.sha256(item.path.read_bytes()).hexdigest() == digest
            ):
                return item
        name = _numbered(source.name if _plain(source.name) else "file", set(self._state))
        self._folder.mkdir(parents=True, exist_ok=True)
        (self._folder / name).write_bytes(content)
        self._state[name] = _LOCAL
        self._save()
        return InboxItem(name, self._folder / name, False)

    def remove(self, name: str) -> None:
        """Out of the inbox; from the server too, at the next sync."""
        state = self._state.get(name)
        if state is None:
            return
        copy = self._copy(name)
        if copy is not None:
            copy.unlink()
        if state == _LOCAL:
            del self._state[name]
        else:
            self._state[name] = _REMOVED
        self._save()

    async def fetch(self, name: str, server: NextcloudServer | None) -> Path | None:
        """This device's copy of ``name``, downloaded if needed; ``None`` when the server
        no longer has it, or cannot be reached (no account)."""
        if self._state.get(name) in (None, _REMOVED):
            return None
        copy = self._copy(name)
        if copy is not None:
            return copy
        if server is None or not has_files(server):  # S095a: a CalDAV server keeps none
            return None
        content = await server.get_file(f"{FOLDER}/{name}")
        if content is None:
            return None
        self._folder.mkdir(parents=True, exist_ok=True)
        (self._folder / name).write_bytes(content)
        return self._folder / name

    async def sync(self, server: NextcloudServer) -> int:
        """Bring the inbox and the server's folder in step; how many files were sent,
        received, or went. A network error stops the run (the caller reports it); a
        write the server refuses waits for the next run."""
        if not has_files(server):  # S095a: the inbox stays on the device
            return 0
        listed = {n for n in await server.list_files(FOLDER) if _plain(n)}
        changes = 0
        for name, state in sorted(self._state.items()):
            try:
                if state == _REMOVED:
                    await server.delete_file(f"{FOLDER}/{name}")
                    del self._state[name]
                    listed.discard(name)
                elif state == _LOCAL:
                    changes += await self._send(server, name, listed)
                elif name not in listed:  # imported or removed elsewhere
                    copy = self._copy(name)
                    if copy is not None:
                        copy.unlink()
                    del self._state[name]
                    changes += 1
            except ChangeRefused:
                continue
        for name in sorted(listed - set(self._state)):
            self._state[name] = _REMOTE
            changes += 1
        self._save()
        return changes

    async def _send(self, server: NextcloudServer, name: str, listed: set[str]) -> int:
        copy = self._copy(name)
        if copy is None:  # its copy went: nothing to send
            del self._state[name]
            return 0
        if name in listed:  # taken there by another device's file
            new = _numbered(name, listed | set(self._state))
            shutil.move(copy, self._folder / new)
            del self._state[name]
            self._state[new] = _LOCAL
            name, copy = new, self._folder / new
        kind = mimetypes.guess_type(name)[0] or "application/octet-stream"
        await server.put_file(f"{FOLDER}/{name}", copy.read_bytes(), kind)
        self._state[name] = _SENT
        listed.add(name)
        return 1
