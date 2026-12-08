---
id: S079
title: "A newer file updates a known booking"
epic: import
depends_on: [S004, S014, S028]
status: done
estimate: M
bdd: true
updated: "2026-12-08"
released_in: "0.83.0"
---

## User story

> **As a** traveller who scanned a boarding pass in KDE Itinerary after the flight was
> already in Escale, **I want** importing the newer export to add the ticket to that
> flight, and to be told what the import did, **so that** the barcode is in Escale
> without deleting and importing the flight again.

## Technical description

- Today an import that finds a booking Escale already has (same type, reference,
  departure time and travellers: `store.identity`) keeps only the new documents: the
  booking's JSON-LD stays as it was (S014: "replaces nothing"). A newer file's ticket
  (`reservedTicket.ticketToken`), seat or gate is lost, and nothing says so.
- Rule, from S005's "same reservation" case (KItinerary's `MergeUtil`): the newer file's
  **non-empty** values win, field by field; a value the file leaves empty keeps
  Escale's. It applies to any import: a `.itinerary` export, a PDF, a pass, an e-mail.
  A newer version of a stored pass keeps its own rule (S076a: what the user changed
  since the old pass stays).
- The confirmation sheet says it before anything is saved: on the card of a booking
  Escale already has, an "In Escale" row: "Gets its ticket", "Updated" or "Nothing new".
  When nothing in the file is new, the button says "Update" if something changes.
- Once confirmed, a toast says what was done: "1 booking added", "1 booking updated",
  "Nothing new: already in Escale", or both counts.
- A booking that changes is sent again to the calendar (S008), as any edit.
- S005 itself (batches of travellers) stays deferred.

## Acceptance Criteria

### Scenario: A newer export adds the ticket

* **Given** a flight imported from an `.itinerary` file, without its ticket
* **When** a newer export, in which the boarding pass was scanned, is imported
* **Then** the confirmation says the flight gets its ticket
* **And** after confirming, the flight's full-screen ticket shows the boarding pass barcode
* **And** Escale says one booking was updated

### Scenario: An empty value keeps Escale's

* **Given** a saved train reservation with seat 42
* **When** a file with the same reservation and no seat is imported and confirmed
* **Then** the reservation keeps seat 42

### Scenario: Nothing new

* **Given** the same `.itinerary` file was already imported
* **When** it is imported again and confirmed
* **Then** Escale says nothing was new

### Scenario: A boarding pass known only by its day

* **Given** a saved flight with its departure time and no ticket
* **When** a file holds the same flight known only by its day, with its boarding pass and the traveller's name in capitals
* **Then** the confirmation says the flight gets its ticket
* **And** after confirming, the flight keeps its departure time and has the boarding pass barcode

### Scenario: A copy known only by its day is removed

* **Given** a saved flight with its departure time, and a copy of it known only by its day
* **When** a file with the flight's boarding pass, known only by its day, is imported and confirmed
* **Then** the flight has the boarding pass barcode
* **And** the copy is gone
* **And** Escale says one booking was updated and one copy removed

## Notes

- 2026-12-07: reported by the maintainer. A boarding pass scanned in KDE Itinerary on
  Android, exported to `.itinerary` and imported into Escale, changed nothing, because
  an earlier export already held the flight: "ça ne change rien dans l'import en cours
  alors qu'il y a le billet dans le nouveau. Et je n'ai pas de notification sur ce qui se
  passe". The cause was found in `SqliteReservationStore._add`: a known identity only
  gains document ids, and its JSON-LD is not updated. That is S014's specified behaviour
  ("replaces nothing"), so this is a new story, not a bug fix.
- Not checked: the maintainer's export file itself. That the scanned barcode is in the
  flight's `reservedTicket.ticketToken`, and that the flight keeps the same reference,
  time and travellers, is assumed from KItinerary's data model; the tests use a
  synthetic export.
- 2026-12-07: validated by the maintainer with "newer non-empty wins" ("Le plus récent
  gagne"), over "only fill what Escale lacks". A value corrected by hand in Escale can
  be overwritten by a newer file; the sheet says "Updated" before anything is saved.
- 2026-12-07, delivered in 0.83.0: `importer.refreshed` (the rule), `importer.compare`
  (what the sheet says before saving: new, same, ticket, updated) and `Importer.confirm`,
  which now returns an `Imported` count for the toast. A changed booking is replaced in
  the store, so the calendar gets it again. The confirmation's card has an "In Escale"
  row; the button says "Update" when nothing is new but something changes. Tests:
  `test_s079_newer_file.py` (core), `test_s079_import_updates.py` (sheet and toast).
  S004's test of a confirmed import now finds the toast where it found no dialog.
- 2026-12-08: the maintainer's export (KDE Itinerary 26.08.3, Android) still gave
  "Nothing new". The boarding pass scanned in KDE was a booking of its own, not merged
  into the flight: same reference, but no `departureTime`, only
  `reservationFor.departureDay`, and the name in capitals ("JANE DOE" style, from the
  barcode). Escale's identity (type, reference, departure time, travellers) told it
  apart from the flight. The first import, before 0.83.0, had saved it as a second
  booking; with no time it is in no trip, so nothing showed. Fix, as KDE's own merge
  does it: a transport known only by its day is the same booking as a saved one with
  the same type, reference, flight or train number, day and travellers (case ignored).
  The saved booking takes the file's values and keeps its time. A saved copy known only
  by its day is removed, as chosen by the maintainer ("Remove it").
