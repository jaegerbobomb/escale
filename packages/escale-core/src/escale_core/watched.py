"""The watched folder on Linux (S053): tickets saved in a folder are offered for import.

Escale looks at the folder every few seconds. A file is offered when it is a ticket
(PDF, pkpass, e-mail), not hidden, modified after the watch was turned on, and its size
held still between two looks (a download still being written is not taken). Each file
is offered once, across restarts: its name and time are remembered. Nothing is imported
without the user's confirmation; this module only finds the files.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from escale_core.settings import SettingsFile

SUFFIXES = frozenset({".pdf", ".pkpass", ".eml"})
REMEMBERED = 200
"""How many offered files are remembered; older ones are long out of the window."""


def default_folder() -> str:
    return str(Path.home() / "Downloads")


@dataclass(frozen=True)
class WatchedFolder:
    on: bool = False
    folder: str = ""
    since: float = 0.0
    """Files modified before this time (the watch was turned on) are not offered."""
    offered: tuple[str, ...] = ()
    """The files already offered, as ``name|mtime``."""

    @staticmethod
    def turned(saved: WatchedFolder, on: bool, now: float) -> WatchedFolder:
        """``saved`` switched on (from ``now``) or off."""
        return replace(saved, on=on, since=now if on and not saved.on else saved.since)


def _key(path: Path, mtime: float) -> str:
    return f"{path.name}|{mtime:.0f}"


class FolderWatch:
    """Looks at the watched folder; ``scan`` gives the files to offer, once each."""

    def __init__(self, settings: SettingsFile) -> None:
        self._settings = settings
        self._sizes: dict[Path, int] = {}

    def scan(self) -> list[Path]:
        saved = self._settings.watched()
        folder = Path(saved.folder)
        if not saved.on or not folder.is_dir():
            return []
        ready: list[Path] = []
        keys: list[str] = []
        sizes: dict[Path, int] = {}
        for path in sorted(folder.iterdir()):
            if path.name.startswith(".") or path.suffix.lower() not in SUFFIXES:
                continue
            try:
                stat = path.stat()
            except OSError:
                continue
            key = _key(path, stat.st_mtime)
            if not path.is_file() or stat.st_mtime <= saved.since or key in saved.offered:
                continue
            if self._sizes.get(path) == stat.st_size:
                ready.append(path)
                keys.append(key)
            else:
                sizes[path] = stat.st_size
        self._sizes = sizes
        if keys:
            offered = (*saved.offered, *keys)[-REMEMBERED:]
            self._settings.save_watched(replace(saved, offered=offered))
        return ready
