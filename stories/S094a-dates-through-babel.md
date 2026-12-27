---
id: S094a
title: "Dates written by one module"
epic: comfort
depends_on: []
status: todo
estimate: S
bdd: false
adr: [17]
updated: "2026-12-27"
---

## User story

> **As a** traveller, **I want** every date and time Escale shows written the same way,
> **so that** they read alike everywhere today, and in my language once Escale is
> translated.

## Technical description

- `escale_core.i18n` (ADR-0017) formats days ("Wed 8 Jul"), ranges ("8–10 Jul 2026"),
  times ("13:00") and months with Babel, in British English for now.
- The English tables (`_DAYS`, `_MONTHS` in `import_sheet`, `connections_view`,
  `passes_view`, the timeline's `day_label`) go; every date the user reads goes through
  that module. What the screens show does not change.
- Babel (BSD-3-Clause) becomes a dependency of `escale-core`.

## Acceptance Criteria

- `day(datetime(2026, 7, 8))` is "Wed 8 Jul"; `date_range` of 8 and 10 July 2026 is
  "8–10 Jul 2026"; across months "30 Jun – 2 Jul 2026".
- No `_DAYS`/`_MONTHS` table nor English `strftime` pattern remains outside the module
  (a test greps the sources).
- The screenshots of the timeline, an import sheet and the connections are unchanged.

## Notes

- 2026-12-27 (proposed): first step of S094's split, after investigation #173 (ADR-0017).
- 2026-12-27 (todo): validated by the maintainer ("Je valide l'ADR et les stories").
