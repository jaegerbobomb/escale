---
id: S042b
title: "Put an alternative connection in the trip"
epic: live
depends_on: [S042a]
status: todo
estimate: S
bdd: true
updated: "2026-12-07"
---

## User story

> **As a** traveller who picked another connection, **I want** it in my trip in place of
> the old one, **so that** my timeline stays true.

## Technical description

- Each train or bus of the picked journey becomes a planned booking
  (`reservationStatus: ReservationPending`, no ticket), in the trip of the old one.
- The old booking is kept and marked replaced. **To decide**: how (see Notes).
- The planned connection syncs to the calendar like any booking (S007).

## Acceptance Criteria

### Scenario: Replace a cancelled train

* **Given** a cancelled train
* **When** the user picks an alternative
* **Then** the timeline shows the new connection as planned
* **And** the old train as replaced

## Notes

- Split from S042 on 2026-12-07 (proposed), to validate.
- Question for the maintainer: how is the old booking marked "replaced", so that
  KDE Itinerary still reads it?
  1. `reservationStatus: ReservationCancelled`: KDE Itinerary shows it cancelled;
     simple, but a missed connection is not cancelled.
  2. Kept as it is, and a field only Escale reads (`escaleReplacedBy`) in its JSON-LD:
     KDE Itinerary keeps showing it as a normal booking (to check: whether KItinerary
     keeps an unknown field through its calendar round trip).
  3. On this device only (like S045b's marks): the other devices do not see it.
  Proposed: 1 for a cancelled train, 2 for a missed connection.
- 2026-12-07: validated by the maintainer ("je valide les proposed"), with the
  proposed answer: `ReservationCancelled` for a cancelled train (1), an Escale-only
  field for a missed connection (2).
