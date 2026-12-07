---
id: S045b
title: "Pass changes shown on the booking"
epic: live
depends_on: [S045a]
status: done
bdd: true
updated: "2026-12-07"
released_in: "0.81.0"
---

## User story

> **As a** traveller, **I want** to see on the booking what a newer version of its pass
> changed, **so that** I notice when the gate, seat or time moves.

## Technical description

- When a newer pass changes the booking (S045a, or the user importing it, S076a), the
  fields that changed (gate, seat, boarding or departure time, terminal) are kept with
  their old value, the issuer's name and the time of the update, on the device.
- They are shown old → new on the card and in the detail, with "Updated by <issuer> at
  <time>", until the user opens the detail. Unchanged fields are not marked.
- A notification goes out if notifications are on (S041a), once that story is done.

## Acceptance Criteria

### Scenario: Gate change shown on the booking

* **Given** a boarding pass with gate "K32"
* **When** a newer version with gate "K40" updates it
* **Then** the flight card shows the gate "K32 → K40"
* **And** the detail says "Updated by" the issuer with the time of the update

### Scenario: The mark goes once seen

* **Given** a flight card showing "K32 → K40"
* **When** the user opens its detail and goes back
* **Then** the card shows the gate "K40" without a mark

## Notes

- Split from S045 on 2026-12-05 (proposed).
- Screens to validate from screenshots (card and detail, 1000/500/380 px, light and
  dark).
- 2026-12-06: split validated by the maintainer ("je valide [...] le split").
- 2026-12-07, delivered in 0.81.0: `escale_core.pass_changes` (`changes`, `PassChanges`,
  kept in `pass-changes.json` in the data folder, not synced); `Importer.on_renewed`
  tells it each booking a newer pass updated. A booking is named by its reference. A
  second update keeps the first old value (K32 → K40 → K45 shows K32 → K45); a value
  back to what it was is no longer marked; a value that appears or goes is not a move.
  The detail shows the chips and "Updated by <issuer>" with the day and time of the
  update in the device's time zone; opening it clears the card's marks, and a detail
  open while the pass is updated (S045a) shows the change at once. The notification
  waits for S041a. Demo views `trip-pass-changed`, `flight-pass-changed`.
