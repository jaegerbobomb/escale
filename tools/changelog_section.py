"""Print a version's section of CHANGELOG.md: the notes of its GitHub release (S058a).

Usage: ``python3 tools/changelog_section.py 0.43.0 [CHANGELOG.md]``
"""

from __future__ import annotations

import re
import sys
from pathlib import Path


def section(changelog: str, version: str) -> str:
    """What follows ``## [<version>]`` up to the next heading of that level or the link
    references at the end; empty when the version is not there."""
    lines = changelog.splitlines()
    heading = re.compile(rf"^## \[{re.escape(version)}\]")
    start = next((i for i, line in enumerate(lines) if heading.match(line)), None)
    if start is None:
        return ""
    body: list[str] = []
    for line in lines[start + 1 :]:
        if line.startswith("## ") or re.match(r"^\[[^\]]+\]: ", line):
            break
        body.append(line)
    return "\n".join(body).strip()


def main(argv: list[str]) -> int:
    version = argv[1]
    path = Path(argv[2]) if len(argv) > 2 else Path("CHANGELOG.md")
    found = section(path.read_text(encoding="utf-8"), version)
    if not found:
        print(f"no section for {version} in {path}", file=sys.stderr)
        return 1
    print(found)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
