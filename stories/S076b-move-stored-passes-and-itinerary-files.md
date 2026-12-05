---
id: S076b
title: "Move stored passes; passes in .itinerary files"
epic: import
depends_on: [S076a, S028, S052]
status: todo
estimate: S
bdd: true
updated: "2026-12-04"
---

## User story

> **As a** traveller who imported boarding passes before S076a, **I want** them kept like
> the new ones, and to move them to and from KDE Itinerary, **so that** they can be
> updated too.

## Technical description

- At start-up, once: a `.pkpass` stored as a document under its SHA-256 moves to its
  pass id (`pkpass://<type>/<serial>`, `passes/<type>/<serial>.pkpass`); the bookings'
  `subjectOf` follow. On Nextcloud, the new path is uploaded and the old folder is left
  for one release (another device may still read it), then removed.
- `.itinerary` export (S052) writes the booking passes under
  `passes/<passTypeId>/<serial>.pkpass`, as KDE Itinerary does; import (S028) reads them
  (today they are left out).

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
