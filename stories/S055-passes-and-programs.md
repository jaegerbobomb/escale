---
id: S055
title: "Discount cards and passes"
epic: comfort
depends_on: [S015]
status: split
bdd: true
updated: "2026-12-01"
---

## User story

> **As a** traveller with a rail card, **I want** my discount cards and passes in one place, **so that** I show them at a ticket check without searching.

## Technical description

- A "Passes & programs" page (KDE Itinerary has one; to check its exact scope): schema.org `ProgramMembership` (rail cards, loyalty programs) and non-trip pkpass.
- Validity dates; expired ones greyed with the date.

## Acceptance Criteria

### Scenario: Rail card

* **Given** an imported rail card valid until 2027
* **Then** the page lists it with its barcode and expiry date

## Notes

- Proposed 2026-11-25 to bring Escale close to KDE Itinerary on Android (gap review against apps.kde.org/itinerary and its release notes).
- 2026-12-01: the maintainer chose to keep passes on the device and in the Nextcloud
  `Escale` folder ("Sur l'appareil + Nextcloud"). Split during the night they delegated:
  **S055a** the page and the program memberships (rail cards) kept on the device,
  **S055b** their copy on Nextcloud (ADR-0012), **S055c** wallet passes that belong to
  no trip (`.pkpass`).

