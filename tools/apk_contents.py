"""The Python packages an APK holds (S099, ADR-0018).

    python tools/apk_contents.py APK [--without NAME ...]

Lists the distributions of the APK's ``assets/sitepackages.zip`` (where ``flet build``
puts them); with ``--without``, fails when any of those is there.
"""

from __future__ import annotations

import argparse
import io
import re
import sys
import zipfile
from pathlib import Path


def _normal(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def packages(apk: Path) -> set[str]:
    """The distributions in ``apk``, by their normalised names."""
    with zipfile.ZipFile(apk) as outer:
        inner = zipfile.ZipFile(io.BytesIO(outer.read("assets/sitepackages.zip")))
    found = set()
    for name in inner.namelist():
        top = name.split("/", 1)[0]
        if top.endswith(".dist-info"):
            found.add(_normal(top.removesuffix(".dist-info").rsplit("-", 1)[0]))
    return found


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("apk", type=Path)
    parser.add_argument("--without", nargs="*", default=[])
    args = parser.parse_args(argv)
    found = packages(args.apk)
    unwanted = sorted(found & {_normal(n) for n in args.without})
    print(f"{len(found)} packages:", " ".join(sorted(found)))
    if unwanted:
        print("Not wanted in the APK:", " ".join(unwanted))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
