---
id: S052
title: "Export an .itinerary file"
epic: comfort
depends_on: [S028]
status: done
bdd: true
updated: "2026-11-30"
released_in: "0.44.0"
---

## User story

> **As a** user, **I want** to export a trip or everything as an `.itinerary` file, **so that** I can back up, or open it in KDE Itinerary.

## Technical description

- Same zip layout as S028, as KItinerary's `File` writes it (read in `src/lib/file.cpp`):
  `reservations/<uuid>.json` (the JSON-LD, `subjectOf` naming the documents) and
  `documents/<id>/meta.json` + the file, its name normalised as
  `File::normalizeDocumentFileName` does. Reservation ids are stable (a UUID from the
  booking's identity), so exporting twice gives the same file.
- Main menu: "Export this trip…" (the trip shown) and "Export all trips…"; the system's
  save dialog (Flet's `FilePicker.save_file`, which writes the bytes on Linux, Android
  and the web alike); a toast says how many trips went out.
- Documents not on this device (S009c trimmed them) are left out of the file; the
  bookings still name them.
- Round trip with KDE Itinerary: checked by hand (no KDE Itinerary in CI); in CI, the
  file is read back by Escale's own reader (S028).

## Acceptance Criteria

### Scenario: Export the trip shown

* **Given** two trips, to Lisbon and to Berlin, with Lisbon shown
* **When** the user chooses "Export this trip…" in the main menu
* **Then** an .itinerary file with the Lisbon trip is saved

### Scenario: Export everything

* **Given** two trips, to Lisbon and to Berlin, with Lisbon shown
* **When** the user chooses "Export all trips…" in the main menu
* **Then** an .itinerary file with both trips is saved

## Notes

- Proposed 2026-11-25 to bring Escale close to KDE Itinerary on Android (gap review against apps.kde.org/itinerary and its release notes).
- 2026-11-29: validated by the maintainer (`todo`), with the Android app in scope ("il faut qu'on puisse importer/exporter les .itinerary depuis l'appli Android").
- 2026-11-30, delivered in 0.44.0: `itinerary_file.write_itinerary` writes KItinerary's layout (`reservations/<uuid>.json`, `documents/<id>/meta.json` and the file, names normalised as KItinerary does); ids are uuid5 of the reservation, so the same trips export to the same files. The main menu has "Export this trip…" and "Export all trips…", saved through the system's save dialog (on Android too, not yet tried on a phone). How-to: `docs/how-to/export-your-trips.md`.
