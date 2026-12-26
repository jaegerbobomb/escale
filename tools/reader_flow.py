"""Set up a Nextcloud for S096's test: the Escale/Reader folder, a tag on it, and a
Kitinerary flow on that tag writing to the Personal calendar.

Usage: python3 tools/reader_flow.py URL LOGIN PASSWORD (standard library only).
"""

from __future__ import annotations

import base64
import json
import re
import sys
import urllib.error
import urllib.request
from typing import Any


def ask(method: str, url: str, auth: str, body: bytes | None = None, **headers: str) -> Any:
    request = urllib.request.Request(url, body, method=method)
    request.add_header("Authorization", f"Basic {auth}")
    for name, value in headers.items():
        request.add_header(name.replace("_", "-"), value)
    with urllib.request.urlopen(request) as response:
        return response.headers, response.read()


def _tag(url: str, auth: str, name: str) -> str:
    """The id of the tag ``name``, created if needed."""
    tag = json.dumps({"name": name, "userVisible": True, "userAssignable": True})
    try:
        headers, _ = ask(
            "POST",
            f"{url}/remote.php/dav/systemtags/",
            auth,
            tag.encode(),
            Content_Type="application/json",
        )
        return str(headers["Content-Location"].rsplit("/", 1)[-1])
    except urllib.error.HTTPError as e:
        if e.code != 409:  # 409: it exists
            raise
    props = b'<d:propfind xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns"><d:prop><oc:id/><oc:display-name/></d:prop></d:propfind>'
    _, listed = ask("PROPFIND", f"{url}/remote.php/dav/systemtags/", auth, props, Depth="1")
    for found in re.finditer(rb"<oc:id>(\d+)</oc:id><oc:display-name>([^<]*)<", listed):
        if found.group(2).decode() == name:
            return found.group(1).decode()
    raise RuntimeError(f"no tag {name}")


def main(url: str, login: str, password: str) -> None:
    auth = base64.b64encode(f"{login}:{password}".encode()).decode()
    files = f"{url}/remote.php/dav/files/{login}"
    for folder in ("Escale", "Escale/Reader"):
        try:
            ask("MKCOL", f"{files}/{folder}", auth)
        except urllib.error.HTTPError as e:
            if e.code != 405:  # already there
                raise
    found = b'<d:propfind xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns"><d:prop><oc:fileid/></d:prop></d:propfind>'
    _, listed = ask("PROPFIND", f"{files}/Escale/Reader", auth, found, Depth="0")
    file_id = re.search(rb"<oc:fileid>(\d+)<", listed).group(1).decode()  # type: ignore[union-attr]
    tag_id = _tag(url, auth, "Escale reader")
    try:
        ask("PUT", f"{url}/remote.php/dav/systemtags-relations/files/{file_id}/{tag_id}", auth)
    except urllib.error.HTTPError as e:
        if e.code != 409:  # 409: already tagged
            raise
    # the app compares the calendar to its own json_encode: no spaces, "/" escaped
    calendar = json.dumps([f"principals/users/{login}", "personal"], separators=(",", ":"))
    flow = {
        "class": "OCA\\WorkflowKitinerary\\Operation",
        "name": "",
        "checks": [
            {
                "class": "OCA\\WorkflowEngine\\Check\\FileSystemTags",
                "operator": "is",
                "value": tag_id,
            }
        ],
        "operation": calendar.replace("/", "\\/"),
        "entity": "OCA\\WorkflowEngine\\Entity\\File",
        "events": ["\\OCP\\Files::postCreate"],
    }
    ask(
        "POST",
        f"{url}/ocs/v2.php/apps/workflowengine/api/v1/workflows/user?format=json",
        auth,
        json.dumps(flow).encode(),
        Content_Type="application/json",
        OCS_APIRequest="true",
    )
    print(f"flow on Escale/Reader (tag {tag_id})")


if __name__ == "__main__":
    main(*sys.argv[1:4])
