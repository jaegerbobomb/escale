---
id: S094c
title: "Escale in French"
epic: comfort
depends_on: [S094b]
status: todo
estimate: M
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
* **Then** the tabs read "En cours", "Mes voyages", "Statistiques", and a train's day
  reads "mer. 8 juil."

### Scenario: Untranslated language

* **Given** a system in a language with no catalogue
* **When** Escale opens
* **Then** it is in English

## Notes

- 2026-12-27 (proposed): third step of S094's split (ADR-0017). Screenshots in French at
  the three widths.
- 2026-12-27 (todo): validated by the maintainer ("Je valide l'ADR et les stories").
