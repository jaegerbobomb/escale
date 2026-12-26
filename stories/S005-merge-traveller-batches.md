---
id: S005
title: "Merge reservations into traveller batches"
epic: import
depends_on: [S003]
status: split
bdd: true
updated: "2026-12-26"
---

## User story

> **As a** traveller booking for several people, **I want** one entry per train or
> hotel with everyone on it, **so that** each person's ticket does not clutter my trip.

## Technical description

- Today (checked 2026-12-26): each traveller's ticket is a reservation of its own, as in
  KDE Itinerary, and the timeline shows **one card per reservation**: two tickets for
  TGV 9339 (Alix, Léa) are two cards. The same ticket imported twice is already one
  (S014, S079); a calendar event already holds a batch (S008a).
- A **batch** is the reservations of one incidence, shown together: same type and same
  trip — a train's or bus's number, departure time and station; a flight's number and
  departure day; a stay's place and check-in day; an event's or a table's place and
  start. The storage is not changed: one reservation per traveller, as KDE Itinerary.
- The timeline shows one card per batch, its travellers' initials on it; the detail
  lists every traveller with their seat; **Show Ticket** offers one ticket per
  traveller (a picker when there are several).
- Editing a batch's common fields (times, stations, platform) changes every traveller's
  reservation; a traveller's own (name, seat, reference) only theirs. Deleting asks:
  this traveller, or everyone.
- Core: `batches(reservations)` in `escale_core`, unit-tested per rule.

## Acceptance Criteria

### Scenario: Two travellers on one train

* **Given** a ticket for Alix and a ticket for Léa on TGV 9339 on 8 July
* **When** the trip is shown
* **Then** there is one card for that train, with Alix and Léa on it

### Scenario: Each traveller's ticket

* **Given** that train's card
* **When** the user chooses "Show Ticket"
* **Then** Escale asks whose ticket: Alix or Léa

### Scenario: Another train is another card

* **Given** a ticket for Alix on TGV 9339 and one on IC 9264 on 8 July
* **When** the trip is shown
* **Then** there are two cards

## Notes

- KItinerary's exact rules live in its C++ `MergeUtil`; this port is deliberately
  smaller. Cases it gets wrong are fixed by completing this story (bug doctrine).
- 2026-11-24: deferred by the maintainer: low value next to showing trips and tickets.
  Importing the same ticket twice is handled in S014 (no duplicate).
- 2026-12-26 (proposed again): the maintainer put it back ("partir sur le multi
  voyageur qu'on avait mis de côté") and among the 1.0 criteria. Rewritten from today's
  code: batches are a view over the stored reservations, not a new storage.
- 2026-12-26 (split): validated by the maintainer ("Oui très bien") with the split:
  S005a (one card per batch, the travellers on it, whose ticket) and S005b (editing and
  deleting a batch). The scenarios above are S005a's.
