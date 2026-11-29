"""The app password on a phone (S069): Flet's secure storage, not the system keyring.

``flet-secure-storage`` wraps ``flutter_secure_storage``; on Android its default options
encrypt with AES-GCM under a key wrapped by an RSA key of the Android Keystore, in the
app's private storage. Python's ``keyring`` reaches none of that, hence this adapter, in
the UI package because the core never imports Flet (ADR-0002).
"""

from __future__ import annotations

import logging
from typing import Any, Protocol

log = logging.getLogger(__name__)

PREFIX = "escale.app-password."


class SecureStorage(Protocol):
    """The part of ``flet_secure_storage.SecureStorage`` used here."""

    async def set(self, key: str, value: Any) -> None: ...

    async def get(self, key: str) -> str | None: ...

    async def remove(self, key: str) -> None: ...


class SecurePasswords:
    """A ``PasswordStore`` over the secure storage; when it fails, the password stays in
    memory and ``set`` says it will not outlive the app, as without a keyring."""

    def __init__(self, storage: SecureStorage) -> None:
        self._storage = storage
        self._memory: dict[str, str] = {}

    async def get(self, account: str) -> str | None:
        if account in self._memory:
            return self._memory[account]
        try:
            value = await self._storage.get(PREFIX + account)
        except Exception:
            log.exception("secure storage unreadable")
            return None
        return value if isinstance(value, str) else None

    async def set(self, account: str, password: str) -> bool:
        try:
            await self._storage.set(PREFIX + account, password)
        except Exception:
            log.exception("secure storage unavailable: the password stays in memory")
            self._memory[account] = password
            return False
        return True

    async def delete(self, account: str) -> None:
        self._memory.pop(account, None)
        try:
            await self._storage.remove(PREFIX + account)
        except Exception:
            log.exception("secure storage: could not remove the password")
