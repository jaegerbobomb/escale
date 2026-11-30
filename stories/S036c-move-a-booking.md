---
id: S036c
title: "Move a booking to another trip"
epic: browse
depends_on: [S036b]
status: done
bdd: true
updated: "2026-11-30"
released_in: "0.49.0"
---

## User story

> **As a** traveller, **I want** to move a booking to another trip, **so that** a
> misplaced booking goes where it belongs.

## Technical description

- A booking's detail has a menu (⋮) in its header bar with **Move to Another Trip…**,
  when there is another trip: a window lists the other trips (name and dates);
  choosing one moves the booking there.
- It uses S036b's trip ids: the booking takes the target trip's id (the target's
  bookings get one if they have none), and the bookings left behind keep a trip of
  their own, so that the grouping does not pull them along. The booking takes the
  target's name too, if the user gave it one. It syncs like a merge.

## Acceptance Criteria

### Scenario: Move

* **Given** a trip to Lyon with a hotel and a concert, and a trip to Annecy
* **When** the user moves the concert to the trip to Annecy
* **Then** the trip to Lyon has the hotel, and the trip to Annecy has the concert

## Notes

- Split from S036 on 2026-11-30.
- 2026-11-30: delete moved to S036d. Deleting needs the calendar adapter to learn
  `DELETE` and a record of deleted events to send, which is more than this story's size.
- 2026-11-30, delivered in 0.49.0: `trip_changes.move_booking` pins the booking to the
  target's trip id (a new one for the target if it has none, or several), a new id for
  the bookings left behind, and gives it the target's name. The booking's detail has a
  menu (⋮, `booking_menu`) with **Move to Another Trip…** (dialog, bottom sheet on a
  phone, follows the window across 450 px); the trips are listed in time order. Demo
  view `trip-move`. How-to: `docs/how-to/merge-or-split-trips.md`.
- 2026-11-30, S036e: the booking's menu is always there now, for "Delete Booking…";
  "Move to Another Trip…" shows only when there is another trip (test renamed
  `test_without_another_trip_there_is_nowhere_to_move`).
