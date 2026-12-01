---
id: S055a
title: "Passes & programs: rail cards on the device"
epic: comfort
depends_on: [S015, S028]
status: done
released_in: 0.65.0
bdd: true
updated: "2026-12-01"
---

## User story

> **As a** traveller with a rail card, **I want** my discount cards in one place, with
> their barcode, **so that** I show them at a ticket check without searching.

## Technical description

- A program membership is schema.org `ProgramMembership` as KItinerary writes it:
  `programName`, `membershipNumber`, `member` (a `Person`), `validFrom`, `validUntil`,
  `token` (a barcode, same prefixes as a ticket's: S015). It is kept whole.
- Where it comes from:
  - an imported file the extractor reads as a `ProgramMembership` (a rail card's PDF or
    pass); the import sheet shows it as a card, with its validity, and adds it on
    "Add";
  - a KDE Itinerary export: the `custom/org.kde.itinerary/programs/<id>` entries that
    are a `ProgramMembership`, id kept; other kinds stay "not imported".
- Kept on the device, one JSON file per card in the data folder (`programs/<id>.json`);
  the same card imported again (same program and number, or the same id) replaces the
  old one.
- Main menu → **Passes & programs**: the cards, valid ones first, then by name. Each
  shows its program, the member, its number and "Valid until <date>"; an expired one is
  dimmed with "Expired on <date>". A card opens its barcode full screen on white, as a
  ticket does (S015), with "Remove this card…"; without a barcode, the number large.
- Empty: "No passes yet" and how to add one (import its file).

## Acceptance Criteria

### Scenario: Rail card

* **Given** an imported rail card valid until 2027
* **Then** the page lists it with its barcode and expiry date

### Scenario: Expired card

* **Given** a rail card that expired in 2025
* **Then** the page shows it dimmed with "Expired on" and its date, after the valid ones

### Scenario: From a KDE Itinerary export

* **Given** an `.itinerary` file with a program membership
* **When** the user imports it
* **Then** the card is in Passes & programs with the id it had in KDE Itinerary

## Notes

- Split from S055 on 2026-12-01. The property names were checked against the strings of
  the installed KItinerary library (5.24.5); the `programs/` folder of the export was
  read in KDE Itinerary's sources for S028.
