"""Assemble the project website (GitHub Pages) into ``build/site``.

The page is ``site/index.html``; this script adds what lives elsewhere in the
repository, so nothing is copied by hand and nothing drifts:

- the app icon (``packaging/linux/icons``) and the Adwaita Sans fonts with their licence;
- the screenshots of a few views, taken by ``tools/screenshots.py`` (light and dark);
- the version (``VERSION``) and the progress of each epic, counted from ``stories/``.

Usage::

    uv run python tools/screenshots.py --views trip trips import-found stay-detail \\
        preferences-connected
    python3 tools/build_site.py            # -> build/site/
    python3 tools/build_site.py --no-screenshots   # page only, for a quick look
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ICON = ROOT / "packaging/linux/icons/hicolor/scalable/apps/io.github.jaegerbobomb.Escale.svg"
FONTS = ROOT / "packages/escale-flet/src/escale_flet/assets/fonts"
SHOTS_IN = ROOT / "build/screenshots"
SHOTS: tuple[str, ...] = ("trip", "trips", "import-found", "stay-detail", "preferences-connected")
"""The views the page shows, at 380 px, light and dark."""

EPICS: tuple[tuple[str, str], ...] = (
    ("foundation", "The app shell"),
    ("import", "Tickets, stays, shared places"),
    ("timeline", "Trips and every kind of booking"),
    ("outings", "Evenings out"),
    ("sync", "Nextcloud and Android"),
    ("browse", "All trips, statistics"),
    ("live", "Delays, platforms, alternatives"),
    ("stations", "Station maps, coach layout"),
    ("comfort", "Weather, map, export, Matrix"),
    ("packaging", "Flatpak, APK, iOS later"),
)
"""The ten epics of docs/explanation/roadmap.md, in order."""

FRONT = re.compile(r"\A---\n(.*?)\n---", re.DOTALL)


def epic_progress(stories: Path) -> dict[str, tuple[int, int]]:
    """``epic -> (done, total)``; a split story counts through its parts."""
    done: Counter[str] = Counter()
    total: Counter[str] = Counter()
    for path in stories.glob("S*.md"):
        match = FRONT.match(path.read_text(encoding="utf-8"))
        if match is None:
            continue
        fields = dict(re.findall(r"^(\w+):\s*(.*?)\s*$", match.group(1), re.MULTILINE))
        status = fields.get("status", "")
        epic = fields.get("epic", "")
        if status == "split" or not epic:
            continue
        total[epic] += 1
        if status == "done":
            done[epic] += 1
    return {epic: (done[epic], total[epic]) for epic in total}


def roadmap_html(progress: dict[str, tuple[int, int]]) -> str:
    cards = []
    for number, (epic, label) in enumerate(EPICS, start=1):
        done, total = progress.get(epic, (0, 0))
        percent = round(100 * done / total) if total else 0
        cards.append(
            f'      <div class="step"><b>{number}. {epic}</b><span>{label} · {done}/{total}</span>'
            f'<div class="bar"><i style="width:{percent}%"></i></div></div>'
        )
    return "\n".join(cards)


def build(out: Path, screenshots: bool) -> list[str]:
    """Write the site to ``out``; returns what is missing (empty when complete)."""
    missing: list[str] = []
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(ROOT / "site", out)
    shutil.copy(ICON, out / "icon.svg")
    (out / "fonts").mkdir()
    for name in ("AdwaitaSans-Regular.ttf", "AdwaitaSans-Bold.ttf", "AdwaitaSans-LICENSE.txt"):
        shutil.copy(FONTS / name, out / "fonts" / name)
    if screenshots:
        (out / "screenshots").mkdir()
        for view in SHOTS:
            for scheme in ("light", "dark"):
                name = f"{view}-380-{scheme}.png"
                source = SHOTS_IN / name
                if source.exists():
                    shutil.copy(source, out / "screenshots" / name)
                else:
                    missing.append(name)
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    page = (out / "index.html").read_text(encoding="utf-8")
    page = page.replace("__VERSION__", version)
    page = page.replace("__ROADMAP__", roadmap_html(epic_progress(ROOT / "stories")))
    (out / "index.html").write_text(page, encoding="utf-8")
    return missing


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Assemble the project website.")
    parser.add_argument("--out", type=Path, default=ROOT / "build" / "site")
    parser.add_argument("--no-screenshots", action="store_true")
    args = parser.parse_args(argv)
    missing = build(args.out, screenshots=not args.no_screenshots)
    for name in missing:
        print(f"missing screenshot: {name}", file=sys.stderr)
    print(args.out)
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
