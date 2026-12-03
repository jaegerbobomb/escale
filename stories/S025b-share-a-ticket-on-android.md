---
id: S025b
title: "Share to Escale on Android"
epic: import
depends_on: [S025a, S058a, S019, S028]
status: done
released_in: 0.73.0
bdd: true
updated: "2026-12-03"
adr: [9]
---

## User story

> **As a** traveller on my phone, **I want** to share a place from my maps app, or a
> KDE Itinerary export or a pass from my files, to Escale, **so that** it reaches my
> trips without copying and pasting.

## Technical description

- Escale's own Flet extension `escale-share` (ADR-0009): a Python service
  (`EscaleShare`) with an `on_shared` event, and a Dart service wrapping
  `receive_sharing_intent` 1.9.0 (Apache-2.0, needs Flutter 3.38; Flet 1.1.3 builds
  with 3.47.9). It reports a share made while Escale was closed (`getInitialMedia`,
  then `reset`) and while it runs (`getMediaStream`).
- Intent filters in `[tool.flet.android.activity]`: `SEND` of `text/plain`, and of
  files (`*/*`).
- What a share becomes, with no extractor on Android (ADR-0003):
  - text → the place sheet of S019 (a Google Maps short link, a CoMaps place…);
  - an `.itinerary` file → its import sheet (S028, read on the phone);
  - a `.pkpass` → a wallet pass with no trip (S055c, read on the phone); a boarding
    pass needs the extractor: said so;
  - anything else (a PDF ticket, an e-mail) → the sheet saying it needs the Linux app,
    as for a file chosen on the phone today; S025c sends it there.
- Only a built APK has the extension; `flet run` and the desktop app have no share.

## Acceptance Criteria

### Scenario: A place shared from Google Maps

* **Given** Escale on Android with "Google Maps links" on
* **When** the user shares a Google Maps place to Escale
* **Then** the place sheet shows the place, with "Add as a stay"

### Scenario: A KDE Itinerary export shared from the files app

* **Given** an `.itinerary` file in the files app
* **When** the user shares it to Escale
* **Then** its import sheet lists its reservations

### Scenario: A PDF ticket

* **Given** a ticket PDF in a mail app
* **When** the user shares it to Escale
* **Then** Escale says this file needs the Linux app to be read

## Notes

- 2026-11-28: split of S025 approved by the maintainer; waited for S058's APK builds.
- 2026-12-03: the maintainer: "L'idée c'est surtout de le faire via le partage
  Android". Re-scoped to what the phone can read (places, `.itinerary`, passes); the
  inbox that sends PDF tickets to the Linux app is S025c. Checked from this
  environment: the plugin's API (1.9.0 sources), Flet 1.1.3's intent filter settings
  and extension packaging (flet-cli sources). Not checked: a real share on a device;
  the CI only proves the APK builds. The maintainer tests it on his phone.
- 2026-12-03, first share on the maintainer's phone (a CoMaps place, 0.74.0): Escale
  crashed with "[resolve error] on_shared: tuple index out of range". Flet 1.1.3 reads
  an event handler's annotation at run time to build the event, and `share.py`'s
  `from __future__ import annotations` made it a string, which Flet does not read
  (only `ForwardRef`). Fixed in 0.74.1 by dropping that import. Red → green:
  `test_flet_resolves_the_shared_event_type`. The tests had stubbed the service, so
  none went through Flet's resolver.
