---
id: S094c
title: "Escale in French"
epic: comfort
depends_on: [S094b]
status: done
bdd: true
adr: [17]
updated: "2026-12-27"
---

## User story

> **As a** French-speaking traveller, **I want** Escale in French when my system is in
> French, **so that** I use it without translating in my head.

## Technical description

- The first catalogue, `fr`, translated by the maintainer (or drafted, then reviewed by
  the maintainer before it ships).
- The language is the first of the system's (`page.get_device_info().locales`) that has
  a catalogue; English otherwise; `on_locale_change` switches it.
- The APK and the Flatpak keep only Babel's `root`, `en` and `fr` data (ADR-0017).

## Acceptance Criteria

### Scenario: French system

* **Given** a system in French
* **When** Escale opens on a trip
* **Then** the tabs read "En cours", "Mes voyages", "Statistiques", and a train's day reads "mer. 8 juil."

### Scenario: Untranslated language

* **Given** a system in a language with no catalogue
* **When** Escale opens
* **Then** it is in English

## Notes

- 2026-12-27 (proposed): third step of S094's split (ADR-0017). Screenshots in French at
  the three widths.
- 2026-12-27 (todo): validated by the maintainer ("Je valide l'ADR et les stories").
- 2026-12-27 (done): the French catalogue drafted in full (620 texts, CLDR's three
  plural forms; "many", for millions, takes the ordinary plural), to be reviewed on the
  screenshots and then on Weblate (S094d), which reads the `.po` from this repository.
  The language is the first of Flet's `page.get_device_info().locales` with a catalogue
  (`i18n.pick`), else the environment's (`LANGUAGE`, `LC_ALL`, `LC_MESSAGES`, `LANG`),
  else English; `page.on_locale_change` switches it while Escale is open
  (`Shell.retranslate`). The APK keeps Babel's root, English and French data only
  (764 KB of 32.4 MB, `tool.flet.android.cleanup.package_files`, simulated here on a
  copy of Babel, not on a built APK; a test fails if a catalogue language would be
  deleted). The Flatpak (S057) does not exist yet. French labels are longer: the
  header's view switcher and My trips' filter got room for them (in English too, a
  little wider). Not tried on a phone.
- 2026-12-29 (fix): on Android, Escale stayed in English: the catalogues were looked
  for as plain files, inside `sitepackages.zip`. They are read through
  `importlib.resources`; `test_escale_speaks_french_from_inside_a_zip`, red then green.
