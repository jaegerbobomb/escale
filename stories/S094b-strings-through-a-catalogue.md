---
id: S094b
title: "Every text through the catalogue"
epic: comfort
depends_on: [S094a]
status: done
bdd: false
adr: [17]
updated: "2026-12-27"
---

## User story

> **As a** translator, **I want** every text Escale shows in one catalogue, **so that** I
> can translate Escale without reading its code.

## Technical description

- Every literal the user reads goes through `_()`, `ngettext()` or `pgettext()` from
  `escale_core.i18n` (ADR-0017): the core's texts first (notifications, warnings,
  "Arrived 13:00 · 50 min late"), then the UI's. Sentences built from pieces become whole
  sentences with placeholders.
- `tools/catalogue.py extract` writes `escale.pot`; `compile` writes the `.mo` files. A
  test fails when a source string is missing from the template.
- Still English only: no screen changes.
- Likely in two pull requests (core, then UI) if the diff is too big to review at once.

## Acceptance Criteria

- `escale.pot` lists the core's and the UI's texts; a test regenerates it and finds no
  difference.
- A pseudo-translation used by a test (every text wrapped in brackets) leaves no
  English text unwrapped on the main screens, the import sheet and the preferences.
- The tests still read English.

## Notes

- 2026-12-27 (proposed): second step of S094's split (ADR-0017).
- 2026-12-27 (todo): validated by the maintainer ("Je valide l'ADR et les stories").
- 2026-12-27 (in progress, first pull request): the catalogue's tools and the core's
  texts. `escale_core.i18n` gains `tr`, `ngettext`, `pgettext`, `N_` and `use(language)`
  (gettext, English when there is no catalogue); `tools/catalogue.py` writes
  `escale_core/locale/escale.pot` (no line numbers, no date: it changes with the texts
  only) and the `.mo` files, and `tests/test_catalogue.py` fails when either is stale.
  The core's texts built at call time go through `tr`/`ngettext` (reminders,
  notifications, clocks, border facts, editors' checks, import errors, ticket notices,
  trips' names, sync, OSM kinds); constants are marked `N_` and are translated where
  shown, with the UI's texts in the second pull request (`Problem.text()` already).
  Calendar events keep KDE Itinerary's English summaries: they are data, read by other
  apps. Country names stay the table's English until S094c (Babel has them).
- 2026-12-27 (done, second pull request): the UI's texts. About 320 texts built at run
  time wrapped in `tr` by a codemod (libcst) reviewed file by file; about 200 texts
  defined at import (module constants, tables of labels, the editors' fields) marked
  `N_` and translated where shown (the editor translates its fields' labels and titles,
  the shell its tabs and menus); plurals through `ngettext` (bookings, nights,
  travellers, segments, journeys, forecasts…); sentences built from pieces made whole
  ("leaves in {wait}", "Departure station address"…). The template holds 621 texts.
  `ESCALE_LANGUAGE`/`ESCALE_LOCALES` force a language at start (S094c will read the
  system's), and `tools/catalogue.py pseudo DIR` writes a "xx" catalogue that wraps
  every text in brackets; `test_s094b_pseudo.py` checks the tabs, the preferences and
  the import sheet with it, and 24 more views were looked at on pseudo-translated
  captures. In English nothing changed: the tests read the same strings, and 36
  captures are identical to the pixel. Two flaky tests found on the way (a `.pkpass`
  zipped twice a second apart differs) now zip with a fixed date. Found too: S094a's
  Babel writes September "Sept" in British English, where Escale wrote "Sep".
