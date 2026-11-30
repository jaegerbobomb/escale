---
id: S036c
title: "Delete a trip, move a booking"
epic: browse
depends_on: [S036b]
status: todo
estimate: S
bdd: true
updated: "2026-11-30"
---

## User story

> **As a** traveller, **I want** to delete a trip or move a booking to another trip,
> **so that** cancelled plans and misplaced bookings go away.

## Technical description

- **Delete trip…** removes its bookings after a confirmation, here and in the calendar
  (the adapter learns DELETE). **Move to trip…** on a booking's detail lists the trips.

## Acceptance Criteria

### Scenario: Delete

* **Given** a trip with two bookings
* **When** the user deletes the trip and confirms
* **Then** the trip and its bookings are gone, on every device after sync

## Notes

- Split from S036 on 2026-11-30.
