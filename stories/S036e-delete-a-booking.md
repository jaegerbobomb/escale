---
id: S036e
title: "Delete a booking"
epic: browse
depends_on: [S036d]
status: done
bdd: true
updated: "2026-11-30"
released_in: "0.52.0"
---

## User story

> **As a** traveller, **I want** to delete one booking and keep the rest of its trip,
> **so that** a cancelled train or a booking imported twice goes away alone.

## Technical description

- A booking's menu (⋮ in its detail's header bar, S036c) gets **Delete Booking…**,
  always there; "Move to Another Trip…" stays, when there is another trip.
- A confirmation names the booking; **Delete** removes it here at once, and from the
  calendar at the next sync, with S036d's mechanism (`ReservationStore.delete`): its
  event is deleted, or written again without it when the event holds other bookings.
- The detail closes on the trip, which keeps its other bookings; a toast says what was
  deleted.

## Acceptance Criteria

### Scenario: Delete one booking

* **Given** a trip with two bookings, synced on two devices
* **When** the user deletes one booking and confirms
* **Then** the trip keeps the other booking, on both devices after sync

## Notes

- Asked by the maintainer on 2026-11-30, to try deleting on a phone without losing a
  whole trip ("est-ce que tu peux ajouter la suppression d'un seul segment et pas de
  tout le voyage"); the request is the validation.
- 2026-11-30, delivered in 0.52.0: `trip_changes.delete_booking` (S036d's
  `ReservationStore.delete`, so the core scenario passed at once: the new part is the
  menu). The booking's menu is always there, with **Delete Booking…** and a confirmation
  naming the booking; the detail closes on its trip, or on the next one when it was the
  trip's last booking. Demo view `booking-delete`. How-to: `docs/how-to/delete-a-trip.md`.
