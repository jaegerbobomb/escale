---
id: S094a
title: "Dates written by one module"
epic: comfort
depends_on: []
status: done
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
- 2026-12-27 (done): `escale_core.i18n` (`day`, `long_day`, `day_month`,
  `day_long_month`, `full_date`, `date_range`) on Babel's `format_skeleton`. A date with
  its year and a range are put together there rather than taken whole from CLDR, whose
  British forms differ slightly ("Wed, 8 Jul 2026", "8 – 10 Jul 2026"); English and
  French read the same either way. Times stay `%H:%M` (24-hour in English and French):
  through the module when a language needs otherwise. Checked: the existing tests still
  pass unchanged, and 36 captures (trip, import sheet, stay, connections, passes, a pass;
  three widths, light and dark) are identical to the pixel before and after. Babel adds
  about 11 MB to the APK until S094c keeps only the shipped languages' data.
- 2026-12-28 (fix): the F-Droid trial APK runs its Python packages from
  `sitepackages.zip`, where Babel cannot list nor open its CLDR files ("Not a
  directory: …/sitepackages.zip/babel/locale-data" on My trips). `escale_core.i18n`
  copies them once beside the archive and points Babel at them;
  `test_dates_are_written_with_babel_inside_a_zip`, red then green.
