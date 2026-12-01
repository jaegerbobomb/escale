"""The HTTP client of the online services (S039, S051): niquests, the one the Nextcloud
adapter already uses through caldav.

On Android, Python's ``urllib`` finds no certificate store and every HTTPS request fails;
niquests reads the system's trust store (``wassima``), which is why the sync works there.
Only modules declared in ``sources.NETWORK_MODULES`` may call it.
"""

from __future__ import annotations

from typing import Any

import niquests

TIMEOUT_S = 15


def get_json(url: str, headers: dict[str, str], data: bytes | None = None) -> Any:
    """The JSON answer of a GET, or of a POST when ``data`` is given. Network and HTTP
    errors are ``OSError``; an answer that is not JSON is ``ValueError``."""
    try:
        if data is None:
            answer = niquests.get(url, headers=headers, timeout=TIMEOUT_S)
        else:
            answer = niquests.post(url, data=data, headers=headers, timeout=TIMEOUT_S)
        answer.raise_for_status()
    except niquests.exceptions.RequestException as e:
        raise OSError(f"{type(e).__name__}: {e}") from e
    return answer.json()
