---
id: S076b
title: "Move stored passes; passes in .itinerary files"
epic: import
depends_on: [S076a, S028, S052]
status: done
estimate: S
bdd: true
updated: "2026-12-05"
released_in: "0.79.0"
---

## User story

> **As a** traveller who imported boarding passes before S076a, **I want** them kept like
> the new ones, and to move them to and from KDE Itinerary, **so that** they can be
> updated too.

## Technical description

- At start-up, once: a `.pkpass` stored as a document under its SHA-256 moves to its
  pass id (`pkpass://<type>/<serial>`, `passes/<type>/<serial>.pkpass`); the bookings'
  `subjectOf` follow. It runs with the store's schema version 8. On Nextcloud, the new
  path is uploaded and the old folder is left as it is (another device may still read
  it).
- `.itinerary` export (S052) writes the booking passes under
  `passes/<passTypeId>/<serial>.pkpass`, as KDE Itinerary does; import (S028) reads the
  ones a reservation names with `pkpassPassTypeIdentifier` and `pkpassSerialNumber`, and
  still leaves out the others (a pass with no booking), naming them.

## Acceptance Criteria

### Scenario: A pass stored before S076a moves to its pass id

* **Given** a boarding pass stored as a document under its SHA-256
* **When** Escale starts
* **Then** the pass is kept as `passes/<type>/<serial>.pkpass`
* **And** the booking still opens it

### Scenario: Passes go to KDE Itinerary

* **Given** a flight with its boarding pass `AB123`
* **When** the user exports the trip
* **Then** the file holds `passes/pass.com.example.air/AB123.pkpass`

## Notes

- Split from S076 on 2026-12-04 (proposed).
- Open question: keep the old Nextcloud folder one release, or remove it at once?
- 2026-12-04: split validated by the maintainer ("ok split S076").
- 2026-12-05: the open question had no answer by implementation time; the old Nextcloud
  folder is kept (nothing is deleted on the server). Removing it later is a separate
  change, once every device runs a version with this move.
- Not checked against a real KDE Itinerary export: whether its reservations also name
  the pass in `subjectOf`. Escale reads both ways (the pass fields, and `subjectOf` if
  present).
