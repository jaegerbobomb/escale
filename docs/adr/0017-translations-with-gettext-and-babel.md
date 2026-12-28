# ADR-0017 — Translations with gettext, dates with Babel

- **Status**: accepted (2026-12-27, validated by the maintainer)
- **Date**: 2026-12-27
- **Deciders**: project maintainer (investigation #173, before S094 is split)
- **Related stories**: S094 (S094a–S094d); ADR-0002, ADR-0003

## Context

Escale is in English only: about 1,150 English literals in `escale-flet` and 600 in
`escale-core` (notifications, warnings, "Arrived 13:00 · 50 min late"), counted roughly
with a regular expression on 2026-12-27. Dates are built by hand from English tables
(`_DAYS`, `_MONTHS`, repeated in three modules). The maintainer wants Escale translated
on Weblate, French first (S094). The core never imports Flet (ADR-0002), so whatever
translates must be reachable from the core. Plurals matter: "2 nights", "15 min late",
"3 travellers".

What was checked for this ADR (investigation #173):

- **The system's language**: Flet 1.2 reports it on every platform through
  `page.get_device_info()` (`DeviceInfo.locales`, ordered by preference; the Dart side
  reads `PlatformDispatcher.instance.locales`), and `page.on_locale_change` when the user
  changes it. Read in `flet` 1.2.0's Python package and the `flet` 1.2.0 Dart package
  from pub.dev. Not tried on a phone.
- **Dates**: Babel 2.19 (BSD-3-Clause, pure Python) gives `mer. 8 juil.` in French
  (`format_skeleton("MMMEd")`) and `8–10 juil. 2026` (`format_interval`), and the
  CLDR plural rules. Its `locale-data` is 32.4 MB for every language; `fr`, `en` and
  `root` together are 578 KB.

## Decision

We translate Escale with **gettext** and format dates with **Babel**:

1. **One module in the core**, `escale_core.i18n`: `_()` (gettext), `ngettext()`,
   `pgettext()`, and the date and time formatters (`day()`, `date_range()`, `time()`),
   on top of Babel. Both packages import it; nothing else formats a date for the user.
2. **The catalogue** is `escale_core/locale/<lang>/LC_MESSAGES/escale.po`, with its
   compiled `.mo` committed beside it; a test checks that each `.mo` matches its `.po`,
   and a tool (`tools/catalogue.py`) extracts the strings (Babel's extractor, keywords
   `_`, `ngettext`, `pgettext`) and compiles them.
3. **The language** is the system's: the first of `DeviceInfo.locales` that has a
   catalogue, English otherwise; read once at start, again on `on_locale_change`. No
   setting in a first version.
4. **English stays the source language**, British order as today ("Wed 8 Jul"); the
   tests run with the language forced to English and keep reading English strings.
5. **Packaging** keeps only the shipped languages' Babel data (`root`, `en`, and each
   catalogue's language) in the APK and the Flatpak.
6. **Weblate** reads the `.po` files and opens pull requests on this repository.

## Consequences

**Positive**
- The format GNOME and KDE use, read natively by Weblate, `gettext` in Python's standard
  library: no runtime dependency for the strings.
- Plurals follow each language's rule (`ngettext`), dates its own order and words.
- The duplicated English date tables go.

**Costs / risks**
- Every literal the user reads is wrapped: a large, mechanical change, split by package
  (S094b) so each step stays reviewable.
- Babel adds about 11 MB to the wheel (its compressed size on PyPI) unless pruned: the
  pruning in the APK is to be checked when S094c ships.
- A `.mo` forgotten after a `.po` change: caught by the test.
- Strings built from pieces ("Arrived " + time) must become whole sentences with
  placeholders, or they cannot be translated.

## Rejected alternatives

- **Fluent** (`.ftl`, `fluent.runtime`, Apache-2.0): better at gender and complex
  plurals, but a runtime dependency, less tooling, and not the format the Linux desktops
  and most translators know; Escale's plurals are simple ("n nights").
- **Flutter's localisation** (ARB files, `intl`): unreachable from the core, which builds
  part of the text (ADR-0002).
- **Hand-written date tables per language**: what Escale has for English; does not scale
  past two languages, and gets abbreviations and order wrong.

## Follow-up

- S094 split into S094a (dates through Babel, English), S094b (strings through the
  catalogue, English), S094c (French, the system's language), S094d (Weblate connected,
  with the maintainer's account).
- Hosted Weblate's gratis plan for libre projects: not checked; the maintainer decides in
  S094d.

## Notes

- 2026-12-27 (S094b): the translating function is `tr()`, not gettext's usual `_()`:
  Escale's UI names its event arguments `_` everywhere (`def go(_: Any)`), which would
  hide it inside those handlers. `ngettext`, `pgettext` and `N_` keep their names.
- 2026-12-27 (S094b): CLDR (Babel 2.19) gives French three plural forms (one, many,
  other); a French catalogue fills the three.

## Amendment — 2026-12-28 (S094d)

Point 2 changes: no `.mo` is committed any more. Escale reads each `.po` and compiles it
in memory when the language is chosen (Babel's reader and writer, about 40 ms for the
French catalogue), so that a pull request from Weblate, which changes only a `.po`,
needs nothing else; a committed `.mo` would have been stale in every such pull request,
and a bot recompiling it could not sign the maintainer's commits. The test now checks
the template and that no translation would break Escale: a `.po` that cannot be read,
or a placeholder its English text does not have. `tools/catalogue.py update` brings the
`.po` files to the template; Weblate's own add-ons for `.mo` and `msgmerge` stay off.
