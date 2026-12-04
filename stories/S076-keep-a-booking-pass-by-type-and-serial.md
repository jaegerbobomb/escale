---
id: S076
title: "Keep booking passes by type and serial"
epic: import
depends_on: [S003, S009a, S055c]
status: split
estimate: S
bdd: true
updated: "2026-12-04"
---

## User story

> **As a** traveller with a boarding pass in Apple Wallet format, **I want** Escale to
> keep it as the pass of that booking, as KDE Itinerary does, **so that** a newer version
> of the same pass replaces the old one, and the pass can be updated (S045) and exported
> where KDE Itinerary looks for it.

## Technical description

- Today a `.pkpass` that holds a reservation (a boarding pass, a train ticket) is kept
  as an ordinary document, under the SHA-256 of its content. Only a pass that belongs
  to no trip is kept by its type and serial (S055c). SPEC.md asks for both:
  `pkpass://<passTypeId>/<serial>` and `passes/<passTypeId>/<serial>.pkpass`.
- On import, Escale reads the pass's `pass.json` (`zipfile`, as in S055c):
  `passTypeIdentifier`, `serialNumber`, and whether it has `webServiceURL` and
  `authenticationToken` (updatable).
- The reservation records the pass as KItinerary does, with `pkpassPassTypeIdentifier`
  and `pkpassSerialNumber` (to check against the extractor's output for a real boarding
  pass: it may already set them).
- The file is kept under `passes/<passTypeId>/<serial>.pkpass` on the device and under
  `Escale/passes/` on Nextcloud (S009a's layout), not under `documents/`.
- A pass with the same type and serial replaces the stored one; the booking keeps its
  id and its edits. Re-importing the same pass changes nothing.
- Existing data: a `.pkpass` already stored as a document moves to its pass id once, at
  start-up; the booking's link follows.
- Export (S052) and `.itinerary` import (S028) use the same ids, so a pass goes back
  and forth with KDE Itinerary unchanged.

## Acceptance Criteria

### Scenario: A boarding pass is kept by its type and serial

* **Given** a boarding pass `.pkpass` of type `pass.com.example.air` and serial `AB123`
* **When** the user imports it
* **Then** the flight's booking names the pass `pkpass://pass.com.example.air/AB123`
* **And** the file is kept as `passes/pass.com.example.air/AB123.pkpass`

### Scenario: A newer version replaces the old one

* **Given** the boarding pass `AB123` is imported, with gate "K32"
* **When** the user imports a newer `AB123` with gate "K40"
* **Then** there is still one flight booking
* **And** its pass shows gate "K40"

### Scenario: A pass stored before this change moves to its pass id

* **Given** a boarding pass stored as a document under its SHA-256
* **When** Escale starts
* **Then** the pass is kept as `passes/<type>/<serial>.pkpass`
* **And** the booking still opens it

## Notes

- Proposed 2026-12-03: gap found between SPEC.md and the code (trip passes kept as
  documents). Unblocks S045 (pass updates).
- Numbered S074 in the maintainer's patch; S074 was already taken ("Add menu by
  context, New trip"), so it is S076 (`scripts/next_story_id.py`).
- 2026-12-04: validated by the maintainer ("S076 et S045 en todo").
- 2026-12-04: over ~300 lines of production code, split into S076a (new imports kept
  by type and serial, locally and on Nextcloud) and S076b (stored passes moved;
  passes in `.itinerary` files); validated by the maintainer ("ok split S076").
