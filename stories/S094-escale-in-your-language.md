---
id: S094
title: "Escale in your language"
epic: comfort
depends_on: []
status: split
bdd: true
updated: "2026-12-27"
---

## User story

> **As a** traveller who does not read English, **I want** Escale in my language, its
> dates and times written as my language writes them, **so that** I can use it without
> translating in my head.

## Technical description

- Every string the user reads goes through one translation call: the UI (`escale-flet`)
  and the texts the core builds (notifications, warnings, "Arrived 13:00 · 50 min late").
  Today they are English literals spread over the code.
- Dates and times follow the language ("mer. 8 juil." in French), not `strftime` in
  English.
- The language is the system's (desktop locale, Android's), English when it is not
  translated; no setting in a first version.
- Translations are made on Weblate, which opens pull requests on this repository; French
  first, done by the maintainer.
- To settle before coding (an `investigation` issue, outcome in an ADR):
  - **gettext** (`.po`, the format KDE and GNOME use and Weblate reads best) or
    **Fluent**;
  - how a Flet app reads the system's language on Linux and Android, and how the
    catalogues are bundled in the APK and the Flatpak;
  - Babel (BSD) for dates, or what Flet offers;
  - hosted Weblate's free plan for libre projects, or another instance (not checked).
- Tests keep reading English: they run with the language forced to English.

## Acceptance Criteria

### Scenario: French system

* **Given** a system in French and the French translation shipped
* **When** Escale opens on a trip
* **Then** the tabs read "En cours", "Mes voyages", "Statistiques", and a train's day
  reads "mer. 8 juil."

### Scenario: Untranslated language

* **Given** a system in a language with no translation
* **When** Escale opens
* **Then** it is in English

## Notes

- 2026-12-26 (proposed): asked by the maintainer ("Il faudra localiser l'appli",
  Weblate). Too big for one story (every screen's strings): to split once the
  investigation is settled, likely S094a (strings and dates through the catalogue,
  English only), S094b (French), S094c (Weblate connected, which needs the
  maintainer's Weblate account).
- 2026-12-26 (todo): validated by the maintainer ("Oui très bien"). Its investigation
  comes first; the split follows its outcome.
- 2026-12-27: investigation #173 settled in ADR-0017 (proposed: gettext, Babel, the
  system's language from Flet's `DeviceInfo.locales`). Split proposed into S094a (dates
  through one module), S094b (every text through the catalogue), S094c (French), S094d
  (Weblate); this story moves to `split` once they are validated.
- 2026-12-27 (split): S094a–S094d and ADR-0017 validated by the maintainer.
