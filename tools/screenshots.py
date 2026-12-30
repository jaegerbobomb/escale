"""Capture the Flet UI for visual review (issue #11, `visual-review` module).

Serves the app with Flet's web client on localhost and drives it with Playwright:
every view in ``VIEWS``, at every width in ``WIDTHS``, light and dark. Each view is
loaded once per colour scheme at the widest width and then resized, so the captures
also exercise the shell's live re-layout.

    uv run python tools/screenshots.py                # -> build/screenshots/
    uv run python tools/screenshots.py --out shots --views current

Needs a Chromium for Playwright: ``uv run playwright install chromium`` once, or point
``--chromium`` (or ``ESCALE_CHROMIUM``) at an existing binary.
"""

from __future__ import annotations

import argparse
import contextlib
import os
import socket
import subprocess
import sys
import time
import urllib.request
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]

VIEWS: dict[str, str] = {
    "current": "/",
    "trips": "/trips",
    "statistics": "/statistics",
    # Demo routes (ESCALE_DEMO=1): the import sheets on a synthetic ticket.
    "import-found": "/import-found",
    "import-nothing": "/import-nothing",
    # A concert on its own, offered as a new outing (S032, #136).
    "import-outing": "/import-outing",
    # A newer file gives a stored flight its ticket: the sheet, then the toast (S079).
    "import-update": "/import-update",
    # "Add barcode…" on a train's detail, two codes found in a file, one added (S026a).
    "barcode-add": "/barcode-add",
    "barcode-choose": "/barcode-choose",
    "barcode-added": "/barcode-added",
    # Scanning with the phone's camera (S026b): the detail's action, the camera's sheet,
    # the camera refused, a new event whose QR code was scanned.
    "scan-detail": "/scan-detail",
    "scan-camera": "/scan-camera",
    "scan-refused": "/scan-refused",
    "scan-new-event": "/scan-new-event",
    "import-updated": "/import-updated",
    "import-phone": "/import-phone",
    # The current trip, 40 minutes before its first train (S010b).
    "trip": "/trip",
    # Jump index: jumped to the museum (S011); a segment's detail (S011).
    "trip-jump": "/trip-jump",
    "trip-detail": "/trip-detail",
    # A document added to the museum's booking, beside its ticket (S088).
    "event-documents": "/event-documents",
    "trip-live": "/trip-live",
    # The first train's timetable says 4 min later than its booking: detail, card (S090).
    "timetable-offer": "/timetable-offer",
    "trip-timetable": "/trip-timetable",
    # The next departures from the first train's station (S086).
    "departures": "/departures",
    # A place shared from a maps app: pasted, then understood (S019).
    "shared-paste": "/shared-paste",
    "shared-found": "/shared-found",
    # A shared place given to a booking of the trip (S075b).
    "shared-for-booking": "/shared-for-booking",
    "shared-bookings": "/shared-bookings",
    # Live data on the timeline: a train 15 min late, platform changed; one cancelled (S040b).
    "trip-delayed": "/trip-delayed",
    "trip-cancelled-live": "/trip-cancelled-live",
    # A flight's detail, with "Share flight" (S016).
    "flight-detail": "/flight-detail",
    # A flight to Beauvais, warned about: its detail, its card (S084).
    "flight-misleading": "/flight-misleading",
    "trip-misleading": "/trip-misleading",
    # A flight whose boarding pass is followed for newer versions (S045a).
    "flight-pass-updates": "/flight-pass-updates",
    # A newer pass moved the flight's gate and time: its card, its detail (S045b).
    "trip-pass-changed": "/trip-pass-changed",
    "flight-pass-changed": "/flight-pass-changed",
    # The Inbox (S025c): its card on Trips and its sheet on Linux; on a phone, its
    # sheet and the sheet after sharing a PDF; a file's bin asking first.
    "my-trips-inbox": "/my-trips-inbox",
    "inbox-sheet": "/inbox-sheet",
    "inbox-remove": "/inbox-remove",
    "inbox-phone": "/inbox-phone",
    "inbox-kept": "/inbox-kept",
    # A file the phone cannot read, its Nextcloud asked to read it (S096).
    "inbox-read": "/inbox-read",
    "read-nothing": "/read-nothing",
    # The hotel's detail: address, room, contact, "Manage booking" (S017a).
    "stay-detail": "/stay-detail",
    # The hotel's editor (S017b).
    "stay-editor": "/stay-editor",
    # Countries suggested as "Se" is typed in the stay's country (S097).
    "stay-editor-country": "/stay-editor-country",
    # The country it will keep: one named in German, one Escale does not know (S102).
    "stay-editor-country-known": "/stay-editor-country-known",
    "stay-editor-country-unknown": "/stay-editor-country-unknown",
    # The preferences: empty, after a refused password, connected (S006b).
    "preferences": "/preferences",
    "preferences-refused": "/preferences-refused",
    "preferences-connected": "/preferences-connected",
    # Connected to a CalDAV server that is not a Nextcloud: what stays here (S095b).
    "preferences-caldav": "/preferences-caldav",
    # ... and after a sync that failed, with its reason (S066).
    "preferences-sync-failed": "/preferences-sync-failed",
    "preferences-phone": "/preferences-phone",
    # The home country, under the account (S087).
    "preferences-home": "/preferences-home",
    # The home place (S043c): addresses found, then the one picked.
    "preferences-home-found": "/preferences-home-found",
    "preferences-home-set": "/preferences-home-set",
    # About Escale: version, licence, links (S070).
    "about": "/about",
    # The toast after a change made here gave way to one made elsewhere (S008c).
    "changed-elsewhere": "/changed-elsewhere",
    # The hotel's document opened offline before it reached the device (S009b).
    "document-not-here": "/document-not-here",
    # "My trips": trips and outings, then one opened as a pushed page (S035).
    # The flight editor (S029a).
    "flight-editor": "/flight-editor",
    # Its departure's date picker, opened from the calendar button (S029a).
    "flight-editor-date": "/flight-editor-date",
    # "Add manually…": the kinds of booking, then a new stay's editor (S018).
    "add-manually": "/add-manually",
    "new-stay": "/new-stay",
    # The trip with its first train cancelled, and once that train has arrived (S010c).
    "trip-cancelled": "/trip-cancelled",
    "connections": "/connections",
    "connections-off": "/connections-off",
    "connection-picked": "/connection-picked",
    "connection-used": "/connection-used",
    "trip-later": "/trip-later",
    # A train that arrived 50 min late, kept once over: its card and detail (S093).
    "trip-real-times": "/trip-real-times",
    "trip-real-times-detail": "/trip-real-times-detail",
    # Two tickets on one train, one card; its tickets; the detail's travellers (S005a).
    "batch": "/batch",
    "batch-ticket": "/batch-ticket",
    # The travellers' tickets side by side: the first, then the second as swiped (S104).
    "batch-ticket-next": "/batch-ticket-next",
    "batch-detail": "/batch-detail",
    # Deleting a batch's card: this traveller, or everyone (S005b).
    "batch-delete": "/batch-delete",
    # The trip with a rental car's pick-up and drop-off cards (S031b).
    "trip-car": "/trip-car",
    # The hotel's candidates from OpenStreetMap (S023a).
    "stay-complete": "/stay-complete",
    # An event's place found in OpenStreetMap, from its detail and its editor (S075a).
    "event-osm": "/event-osm",
    "event-find": "/event-find",
    "event-find-candidates": "/event-find-candidates",
    "event-find-filled": "/event-find-filled",
    # The places to stay near London (S023b).
    "stays-nearby": "/stays-nearby",
    # The museum's editor, and a new restaurant table's (S031a).
    "event-editor": "/event-editor",
    "event-editor-travellers": "/event-editor-travellers",
    "new-restaurant-travellers": "/new-restaurant-travellers",
    "new-restaurant": "/new-restaurant",
    # The first train's editor (S012).
    "train-editor": "/train-editor",
    # A coach trip's editor, and a new ferry crossing's (S030).
    "bus-editor": "/bus-editor",
    "new-ferry": "/new-ferry",
    # A flight added by hand, its airports chosen by IATA code (S029b).
    "new-flight": "/new-flight",
    # ... a new train opened from the London trip: its date is the trip's (S067).
    "trip-new-train": "/trip-new-train",
    # A new train looked up by its number: its arrivals offered (S091).
    "look-up": "/look-up",
    # Renaming the London trip (S036a).
    "trip-rename": "/trip-rename",
    "trip-split": "/trip-split",
    "trip-move": "/trip-move",
    "trip-delete": "/trip-delete",
    # The Statistics tab with the demo's trips, the London trip's year (S037).
    "statistics-year": "/statistics-year",
    # The confirmation that deletes one booking, the first train (S036e).
    "booking-delete": "/booking-delete",
    # A weekend in Paris when the clocks go back; the London trip shows its two zones (S050).
    "trip-dst": "/trip-dst",
    "trip-dakar": "/trip-dakar",
    "trip-day-only": "/trip-day-only",
    "trips-undated": "/trips-undated",
    "undated-list": "/undated-list",
    "undated-detail": "/undated-detail",
    "trip-border": "/trip-border",
    # From home to the first train with a home place, Transitous on, then off (S043d).
    "trip-from-home": "/trip-from-home",
    "trip-from-home-off": "/trip-from-home-off",
    # The ways between the London trip's station, hotel and venues (S043e).
    "trip-between": "/trip-between",
    "welcome": "/welcome",
    "trip-weather": "/trip-weather",
    "trip-stay": "/trip-stay",
    "preferences-weather": "/preferences-weather",
    "watched-ticket": "/watched-ticket",
    "preferences-watched": "/preferences-watched",
    # Passes & programs: a rail card found by an import, the list, one card (S055a).
    "import-card": "/import-card",
    "import-wallet": "/import-wallet",
    "passes": "/passes",
    "pass": "/pass",
    # A planned outing: its window, then the outing with a dinner booked since (S033).
    "new-outing": "/new-outing",
    "outing-planned": "/outing-planned",
    # A planned trip: its window, the trip with a stay booked since, the trip and its card
    # before any booking (S074).
    "new-trip": "/new-trip",
    "trip-planned": "/trip-planned",
    "trip-planned-empty": "/trip-planned-empty",
    "my-trips-planned": "/my-trips-planned",
    # A new coach trip keeping the file of an import that found nothing (S064).
    "new-bus-attached": "/new-bus-attached",
    "my-trips": "/my-trips",
    "my-trips-opened": "/my-trips-opened",
    # An outing's page, to come and past, and its concert's detail (S103).
    "outing": "/my-trips-outing",
    "outing-past": "/my-trips-outing-past",
    "outing-event": "/my-trips-outing-event",
    # The confirmation of a KDE Itinerary export (S028).
    "import-itinerary": "/import-itinerary",
    # The first train's ticket, full screen (S015).
    "ticket": "/ticket",
    # The "Add" menu, opened by a click (see CLICKS).
    "add-menu": "/",
    # The same menu in a trip, in My trips, and in a trip opened from it (S074).
    "add-menu-trip": "/trip",
    "add-menu-trips": "/my-trips",
    "add-menu-opened": "/my-trips-opened",
}
"""View name -> route. Add a view here when a story adds or changes one."""

CLICKS: dict[str, tuple[tuple[int, int], tuple[int, int]]] = {
    # "Add" is at the start of the header bar (S061): its menu arrow, or the "+" button.
    "add-menu": ((102, 28), (28, 28)),
    "add-menu-trip": ((102, 28), (28, 28)),
    "add-menu-trips": ((102, 28), (28, 28)),
    "add-menu-opened": ((222, 28), (72, 28)),
}
"""View name -> point to click, in px from the top-LEFT corner, before each capture:
(on a window 550 px wide or more, under 550 px)."""

SCROLLS: dict[str, int] = {
    # S041d: the phone's reminders, halfway down Preferences; the demo scrolls the
    # dialog to them, but a narrow window rebuilds it as a sheet, at its top.
    "preferences-phone": 1650,
    # S087: the home country, under the account.
    "preferences-home": 1150,
    "preferences-home-found": 1150,  # S043c
    "preferences-home-set": 1150,
}
"""View name -> pixels to scroll down with the mouse wheel, under 450 px."""

WIDTHS = (1000, 500, 380)
HEIGHT = 720
SCHEMES = ("light", "dark")
SETTLE_S = 1.5
"""Time for Flutter to lay out and paint after a load or a resize."""


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@contextlib.contextmanager
def serve_app(port: int, timeout_s: float = 60) -> Iterator[str]:
    """Run the app as a local web server for the duration of the block."""
    url = f"http://127.0.0.1:{port}"
    proc = subprocess.Popen(
        [sys.executable, "-m", "escale_flet", "--web", "--port", str(port)],
        cwd=ROOT,
        env={**os.environ, "ESCALE_DEMO": "1"},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    try:
        deadline = time.monotonic() + timeout_s
        while True:
            if proc.poll() is not None:
                err = proc.stderr.read().decode() if proc.stderr else ""
                raise RuntimeError(f"the app exited before serving:\n{err}")
            try:
                with urllib.request.urlopen(url, timeout=1):
                    break
            except OSError:
                if time.monotonic() > deadline:
                    raise TimeoutError(f"the app did not answer on {url}") from None
                time.sleep(0.3)
        yield url
    finally:
        proc.terminate()
        proc.wait(timeout=10)


BATCH = 20
"""Views served by one app server: a fresh server for each batch (see ``capture``)."""
PAGE_TIMEOUT_MS = 90_000
"""Loading Flutter's engine in a headless Chromium on a shared CI runner sometimes takes
more than Playwright's default 30 s."""


def capture(out: Path, views: list[str], chromium: str | None, scale: float) -> list[Path]:
    """Each view in a browser of its own, and a fresh app server every ``BATCH`` views:
    on CI runners, one browser for every view (some 120 pages) crashed ("Target
    crashed"), and pages sometimes never loaded within 30 s, early or late in the run,
    though they load in about 2 s locally. A view that fails is tried once more, in a
    fresh browser, and the retry is printed; a second failure stops the run."""
    out.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    shots = [(scheme, view) for scheme in SCHEMES for view in views]
    with sync_playwright() as pw:
        for start in range(0, len(shots), BATCH):
            with serve_app(_free_port()) as url:
                for scheme, view in shots[start : start + BATCH]:
                    print(f"{view} ({scheme})", file=sys.stderr, flush=True)
                    try:
                        written += _shoot(pw, url, out, view, scheme, chromium, scale)
                    except PlaywrightError as e:  # once, in a fresh browser; logged
                        first = str(e).splitlines()[0]
                        print(f"  retrying {view} ({scheme}): {first}", file=sys.stderr, flush=True)
                        written += _shoot(pw, url, out, view, scheme, chromium, scale)
    return written


def _shoot(
    pw: Any, url: str, out: Path, view: str, scheme: str, chromium: str | None, scale: float
) -> list[Path]:
    written: list[Path] = []
    browser = pw.chromium.launch(executable_path=chromium)
    try:
        context = browser.new_context(
            viewport={"width": WIDTHS[0], "height": HEIGHT},
            color_scheme=scheme,
            device_scale_factor=scale,
        )
        page = context.new_page()
        page.set_default_timeout(PAGE_TIMEOUT_MS)
        page.goto(url + VIEWS[view], wait_until="networkidle")
        page.wait_for_selector("flutter-view", state="attached")
        time.sleep(SETTLE_S * 2)  # first paint also loads the fonts
        for width in WIDTHS:
            page.set_viewport_size({"width": width, "height": HEIGHT})
            time.sleep(SETTLE_S)
            if view in CLICKS:
                page.keyboard.press("Escape")
                time.sleep(SETTLE_S / 2)
                wide, narrow = CLICKS[view]
                x, y = wide if width >= 550 else narrow
                page.mouse.click(x, y)
                time.sleep(SETTLE_S)
            if view in SCROLLS and width < 450:  # where a dialog becomes a sheet
                page.mouse.move(width / 2, HEIGHT * 0.7)
                page.mouse.wheel(0, SCROLLS[view])
                time.sleep(SETTLE_S)
            path = out / f"{view}-{width}-{scheme}.png"
            page.screenshot(path=str(path))
            written.append(path)
    finally:
        browser.close()
    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out", type=Path, default=ROOT / "build" / "screenshots")
    parser.add_argument("--views", nargs="+", choices=sorted(VIEWS), default=list(VIEWS))
    parser.add_argument("--chromium", default=os.environ.get("ESCALE_CHROMIUM"))
    parser.add_argument("--scale", type=float, default=2.0, help="device pixel ratio")
    args = parser.parse_args(argv)
    for path in capture(args.out, args.views, args.chromium, args.scale):
        print(path.relative_to(ROOT) if path.is_relative_to(ROOT) else path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
