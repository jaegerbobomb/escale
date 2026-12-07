---
id: S026
title: "Add a barcode to a reservation"
epic: import
depends_on: [S015]
status: split
estimate: M
bdd: true
updated: "2026-12-07"
---

## User story

> **As a** traveller with a ticket only on paper or in a screenshot, **I want** to attach its barcode to the reservation, **so that** the full-screen ticket (S015) shows it at the gate.

## Technical description

- On a reservation: "Add barcode" → scan with the camera (Android) or pick an image or PDF (all platforms). KDE Itinerary has the same action ("manually add ticket barcodes to existing reservations", release notes).
- Decoding: QR, Aztec, PDF417, DataMatrix. Library to choose (GPL-compatible, works in Flet on Android); camera access in Flet to check.
- The raw barcode content is stored in the reservation's `reservedTicket.ticketToken` as KItinerary does; the image itself is not kept.
- On Linux, an image or PDF can also go through `kitinerary-extractor`, which may recognise a railway barcode (UIC 918.3, FCB) and fill the reservation (to check).
- A ticket just bought at a counter (a museum, a concert): "Add barcode" is also offered in the editor of a new event (S031a), so that the booking and its barcode are made in one go. The barcode itself is not read for the date or the place: a venue's code is an opaque number only its gates understand.
- Camera and decoder: investigation #90.

## Acceptance Criteria

### Scenario: Scan a QR code

* **Given** a train reservation without a ticket
* **When** the user scans a QR code
* **Then** the full-screen ticket shows that QR code

### Scenario: A museum ticket just bought

* **Given** the editor of a new event, with its name and time filled in
* **When** the user scans the ticket's QR code and saves
* **Then** the event is in the timeline
* **And** its full-screen ticket shows that QR code

### Scenario: Nothing recognised

* **Given** a picture without any barcode
* **When** the user picks it
* **Then** Escale says no barcode was found and changes nothing

## Notes

- Proposed 2026-11-25 to bring Escale close to KDE Itinerary on Android (gap review against apps.kde.org/itinerary and its release notes).
- 2026-12-01: the maintainer asked about scanning a museum ticket just bought, to show its QR
  code ("et idéalement récupérer les infos dessus"). The new-event scenario was added; the
  details stay typed by hand, the code carries none. Camera and decoder: investigation #90.
- 2026-12-07: split proposed along investigation #90's findings: **S026a** (the
  `zxing-cpp` decoder; a picture or a PDF, on Linux; the phone keeps the picture in the
  Inbox for Linux), **S026b** (the camera on Android, with a `zxing-cpp` build for
  Android). Validated by the maintainer the same day: this story is `split`.
