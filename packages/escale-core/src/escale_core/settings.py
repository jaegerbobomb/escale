"""The device's settings file (S006b): per device, never synced, never a secret.

A JSON file in ``$XDG_CONFIG_HOME/escale``. Each feature owns one key of it and leaves
the others untouched, so that settings added by later stories survive an older save.
"""

from __future__ import annotations

import json
import os
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from escale_core.home_place import HomePlace
from escale_core.transfers import LeaveHome
from escale_core.watched import WatchedFolder, default_folder

_ACCOUNT = "nextcloud"
_OPTIONS = "options"
_WATCHED = "watched_folder"
_IGNORED = "ignored_warnings"
_HOME = "home_country"
_REAL = "real_times"
_HOME_PLACE = "home_place"
_LEAVE_HOME = "leave_home"
REMINDERS = "calendar_reminders"
DEPARTURE_REMINDERS = "departure_reminders"
"""Reminders planned on the phone before each departure (S041d); on by default."""
TICKET_NOTICES = "ticket_notices"
"""The ticket in a lasting notification while it is about to be needed (S083); on."""
"""Whether the events Escale writes carry its reminders (S065); on by default."""


def default_config_dir(env: Mapping[str, str] = os.environ) -> Path:
    """``$XDG_CONFIG_HOME/escale``, or ``~/.config/escale``."""
    base = env.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "escale"


@dataclass(frozen=True)
class AccountSettings:
    """The Nextcloud account, without its password (that goes to the keyring)."""

    url: str = ""
    login: str = ""
    calendar: str = ""
    """The chosen calendar's URL; empty until the user picks one."""
    kind: str = "nextcloud"
    """``nextcloud``, or ``caldav`` for a CalDAV server without files (S095a)."""


class SettingsFile:
    def __init__(self, path: Path) -> None:
        self.path = path

    def _read(self) -> dict[str, Any]:
        try:
            data = json.loads(self.path.read_text())
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    def account(self) -> AccountSettings:
        saved = self._read().get(_ACCOUNT)
        if not isinstance(saved, dict):
            return AccountSettings()
        return AccountSettings(
            **{k: v for k, v in saved.items() if k in AccountSettings.__dataclass_fields__}
        )

    def save_account(self, account: AccountSettings | None) -> None:
        """Write the account, or remove it (``None``), keeping every other setting."""
        data = self._read()
        if account is None:
            data.pop(_ACCOUNT, None)
        else:
            data[_ACCOUNT] = asdict(account)
        self._write(data)

    def watched(self) -> WatchedFolder:
        """The watched folder (S053): off, on ``~/Downloads``, until set."""
        saved = self._read().get(_WATCHED)
        if not isinstance(saved, dict):
            return WatchedFolder(folder=default_folder())
        offered = saved.get("offered")
        return WatchedFolder(
            on=saved.get("on") is True,
            folder=str(saved.get("folder") or default_folder()),
            since=float(saved.get("since") or 0.0),
            offered=tuple(str(k) for k in offered) if isinstance(offered, list) else (),
        )

    def save_watched(self, watched: WatchedFolder) -> None:
        data = self._read()
        data[_WATCHED] = {**asdict(watched), "offered": list(watched.offered)}
        self._write(data)

    def option(self, name: str, default: bool) -> bool:
        """A device option (``options`` in the file); ``default`` until it is set."""
        saved = self._read().get(_OPTIONS)
        value = saved.get(name) if isinstance(saved, dict) else None
        return value if isinstance(value, bool) else default

    def save_option(self, name: str, value: bool) -> None:
        data = self._read()
        options = data.get(_OPTIONS)
        options = dict(options) if isinstance(options, dict) else {}
        options[name] = value
        data[_OPTIONS] = options
        self._write(data)

    def ignored(self) -> frozenset[str]:
        """The warnings the user chose to ignore (S084), as ``misleading`` keeps them."""
        saved = self._read().get(_IGNORED)
        return frozenset(str(k) for k in saved) if isinstance(saved, list) else frozenset()

    def save_ignored(self, keys: frozenset[str]) -> None:
        data = self._read()
        data[_IGNORED] = sorted(keys)
        self._write(data)

    def home_country(self) -> str | None:
        """The home country the user chose (S087), an ISO code; ``None`` until chosen."""
        saved = self._read().get(_HOME)
        return saved if isinstance(saved, str) and saved else None

    def save_home_country(self, code: str) -> None:
        data = self._read()
        data[_HOME] = code
        self._write(data)

    def home_place(self) -> HomePlace | None:
        """Where the user lives (S043c); ``None`` until set. On this device only."""
        return HomePlace.from_json(self._read().get(_HOME_PLACE))

    def save_home_place(self, place: HomePlace | None) -> None:
        """Keep ``place``; ``None`` removes it."""
        data = self._read()
        if place is None:
            data.pop(_HOME_PLACE, None)
        else:
            data[_HOME_PLACE] = place.to_json()
        self._write(data)

    def leave_home(self) -> dict[str, LeaveHome]:
        """When to leave home for each trip's first train, by booking (S098), as
        ``save_leave_home`` kept it; on this device only."""
        saved = self._read().get(_LEAVE_HOME)
        found: dict[str, LeaveHome] = {}
        for key, value in saved.items() if isinstance(saved, dict) else ():
            leave = LeaveHome.from_json(value)
            if leave is not None:
                found[str(key)] = leave
        return found

    def save_leave_home(self, times: dict[str, LeaveHome]) -> None:
        data = self._read()
        data[_LEAVE_HOME] = {k: v.to_json() for k, v in times.items()}
        self._write(data)

    def real_times(self) -> dict[str, Any]:
        """The real times of trains and buses, by booking (S093), as ``kept`` wrote."""
        saved = self._read().get(_REAL)
        return dict(saved) if isinstance(saved, dict) else {}

    def save_real_times(self, times: dict[str, Any]) -> None:
        data = self._read()
        data[_REAL] = times
        self._write(data)

    def _write(self, data: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps(data, indent=2) + "\n")
        temporary.replace(self.path)


_SOURCES = "network_sources"


class NetworkSources:
    """Which online services Escale may call (S023a; S039 gathers them): each is off
    until the user turns it on, and nothing is sent to a service that is off."""

    def __init__(self, settings: SettingsFile) -> None:
        self._settings = settings

    def enabled(self, name: str) -> bool:
        saved = self._settings._read().get(_SOURCES)
        return isinstance(saved, dict) and saved.get(name) is True

    def set(self, name: str, on: bool) -> None:
        data = self._settings._read()
        sources = data.get(_SOURCES)
        sources = dict(sources) if isinstance(sources, dict) else {}
        sources[name] = on
        data[_SOURCES] = sources
        self._settings._write(data)
