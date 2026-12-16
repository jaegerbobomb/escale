---
id: S088
title: "Add a document to a booking"
epic: import
depends_on: [S009a, S009b]
status: done
bdd: true
updated: "2026-12-16"
---

## User story

> **As a** traveller, **I want** to add any document to a booking that already has its
> ticket (a map, a programme, an invoice), **so that** I find it with the booking,
> without its ticket being replaced.

## Technical description

- On any booking's detail (an event, a table, a stay, a train…), **Add Document…** in
  its menu (⋮, ADR-0008): the system's file chooser (Linux and Android), any file.
- The file becomes a `Document` like an imported one (id = SHA-256 of its content, name,
  MIME type) and is added to the booking's `subjectOf`, after the documents it has. The
  booking's ticket is not touched: `reservedTicket`, its barcode and its pass stay as
  they are, and **Show Ticket** shows the same ticket.
- The file is not given to the extractor: it changes no booking and adds none. A file
  already in the booking (same content) is not added twice.
- The detail lists each added document as a row with its name, opening it as
  **Booking document** does (the local copy, else downloaded, S009b), also when the
  booking has a ticket. The booking's own document (the first) keeps its
  **Booking document** row, or is the one **Show Ticket** opens.
- Sent to Nextcloud as any document (S009a): `Escale/documents/<sha256>/`, and the
  calendar event's booking points to it through `subjectOf`, as KDE Itinerary does
  (SPEC.md § Documents). KDE Itinerary shows it in the booking's documents.
- Not in this story: removing a document from a booking; adding a document by sharing
  it to Escale on Android (S025c's inbox could offer it later).

## Acceptance Criteria

### Scenario: A map for a concert with its ticket

* **Given** a concert whose booking has a ticket
* **When** the user adds "venue-map.pdf" to it
* **Then** its detail offers venue-map.pdf, and Show Ticket shows the same ticket

### Scenario: The document reaches Nextcloud

* **Given** venue-map.pdf added to the concert
* **When** Escale syncs
* **Then** the file is in Escale's documents on Nextcloud, and the concert's booking points to it

## Notes

- 2026-12-15 (proposed): asked by the maintainer ("ajouter un document quelconque à un
  évènement même s'il a déjà un ticket, sans que ça remplace le ticket"). Today a
  booking's documents come only from the files it was imported from; the detail shows a
  single "Booking document" row, and only when there is no ticket. To validate.
- 2026-12-16 (todo): validated by the maintainer ("Parfait fais ça"). Changed while
  building: the booking's own document keeps its "Booking document" row (S015, S017a,
  S061 and their tests name it so), the added ones are rows by their names rather than
  a "Documents" list. A document ticket (an event's PDF) is now always the booking's
  first document: before, Show Ticket opened any document on the device, which could
  have been an added map.
