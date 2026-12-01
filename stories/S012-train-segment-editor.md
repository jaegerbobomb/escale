---
id: S012
title: "Train segment editor"
epic: timeline
depends_on: [S011, S008]
status: done
bdd: true
updated: "2026-12-01"
released_in: "0.33.0"
---

## User story

> **As a** traveller, **I want** to correct a train booking that was read wrongly, **so
> that** my timeline is right without re-importing.

## Technical description

- In the segment detail, "Edit" shows exactly KDE Itinerary's `TrainEditor` fields
  (manual mode): train number; departure date and time, station name, platform and
  address; the same for the arrival; coach (`seatSection`), seat (`seatNumber`) and
  class (`seatingType`); booking reference and name. The train number is written as
  KDE writes it: `trainNumber`, `trainName` removed.
- Validation, as KDE: both station names and the departure time are required; the
  arrival is optional and must be after the departure.
- Real-time data (delay, live platform, weather, occupancy) is never an editor field.
- "Save" updates the raw JSON-LD and the event (through the sync outbox); "Cancel"
  discards.
- "Add → Add manually…" enables **Train** and opens the editor empty (S018, S030).

## Acceptance Criteria

### Scenario: Correcting a seat

* **Given** the detail of a train with coach 12 seat 41
* **When** the user edits the seat to 48 and saves
* **Then** the detail shows coach 12 seat 48
* **And** the change is queued for sync

### Scenario: Cancelling an edit

* **Given** the detail of a train with coach 12 seat 41
* **When** the user edits the seat to 48 and cancels
* **Then** the detail shows coach 12 seat 41

### Scenario: Real-time fields are not editable

* **Given** the detail of a train with coach 12 seat 41
* **When** the user opens the editor
* **Then** no field edits real-time data (delay, live platform)

## Notes

- 2026-11-24: validated by the maintainer (`todo`).
- 2026-11-28: fields aligned with KDE Itinerary's `TrainEditor.qml` (read on the
  `master` branch): it is the bus editor with stations, plus coach and class, so it
  shares S030's editor. The notice saying that real-time data "is fetched
  automatically" is dropped: Escale fetches none yet (the live epic, S038–S039), and
  KItinerary's JSON-LD carries no delay; the third scenario stays as a guard that the
  editor offers no real-time field. "Add manually → Train" comes with it, as Bus and
  Ferry did in S030.
- Delivered in 0.33.0, on S030's editor (`escale_core.transit_edit`,
  `escale_flet.transit_editor`): `TrainFields` adds the coach and the class to the
  bus's fields; the number field is now `number` for both.
- 2026-12-01, completed in 0.61.3 (the maintainer: "un indicateur visuel pour qu'on
  sache que la ',' sépare les voyageurs"): the field "Under the name of" of every editor
  (train, bus, ferry, stay, event, table) is now "Travellers", with "Several travellers?
  Separate their names with commas." under it and an example as its placeholder. Giving
  each traveller a booking of their own stays S005. Test:
  `test_the_travellers_field_says_commas_separate_names`.
