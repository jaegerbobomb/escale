---
id: S005b
title: "Edit or delete a batch of travellers"
epic: import
depends_on: [S005a]
status: done
bdd: true
updated: "2026-12-26"
---

## User story

> **As a** traveller booking for several people, **I want** a change of time or platform
> to apply to everyone on the train, **so that** I do not edit each ticket.

## Technical description

- Editing a batch's common fields (times, stations, platforms, number) changes every
  traveller's reservation; a traveller's own fields (name, seat, reference) only theirs.
- Deleting a batch's card asks: this traveller, or everyone.

## Acceptance Criteria

### Scenario: A new time for everyone

* **Given** a batch for Alix and Léa on TGV 9339
* **When** the user changes its departure time to 10:12 and saves
* **Then** both Alix's and Léa's reservations leave at 10:12

### Scenario: Delete one traveller

* **Given** a batch for Alix and Léa on TGV 9339
* **When** the user deletes it and chooses "Only Léa"
* **Then** Alix's reservation is kept

## Notes

- 2026-12-26 (todo): split from S005, validated by the maintainer.
- 2026-12-26 (done): what a traveller owns is `underName`, `reservedTicket` and
  `reservationNumber`; every other field edited is copied to the batch's other
  reservations.
