---
id: S036d
title: "Delete a trip"
epic: browse
depends_on: [S036b]
status: todo
estimate: M
bdd: true
updated: "2026-11-30"
---

## User story

> **As a** traveller, **I want** to delete a trip, **so that** cancelled plans go away.

## Technical description

- **Delete Trip…** in the main menu removes its bookings after a confirmation, here and
  in the calendar: the adapter learns `DELETE` (with `If-Match`), and the store keeps a
  record of the events to delete until the next sync sends them. An event holding
  bookings of another trip too is written again without the deleted ones.
- A deleted event that changed elsewhere in the meantime (`412`): the server wins, as
  for any conflict (S008c), and the trip comes back.

## Acceptance Criteria

### Scenario: Delete

* **Given** a trip with two bookings
* **When** the user deletes the trip and confirms
* **Then** the trip and its bookings are gone, on every device after sync

## Notes

- Split from S036 on 2026-11-30 (first as part of S036c, moved out the same day).
