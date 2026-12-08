---
id: S026a
title: "Add a barcode from a picture or PDF"
epic: import
depends_on: [S015]
status: done
estimate: M
released_in: 0.84.0
bdd: true
updated: "2026-12-07"
---

## User story

> **As a** traveller with a ticket only in a screenshot or a PDF, **I want** to attach
> its barcode to the reservation, **so that** the full-screen ticket (S015) shows it at
> the gate.

## Technical description

- Part one of S026, after investigation #90: the decoder, and a picture or a PDF as the
  source. No camera here (S026b).
- On a reservation's detail: "Add barcode…" → the file chooser (an image or a PDF).
  Offered when the booking has no barcode yet, and not for stays.
- Core: `escale_core.barcodes`: a `BarcodeReader` port, `read(path) -> list[Found]`,
  and its adapter `zxing_reader()`. Linux: **`zxing-cpp`** (PyPI, Apache-2.0, prebuilt
  wheels): QR, Aztec, PDF417, Code 128. It is also what KItinerary decodes
  with. `zxing-cpp` and Pillow are an optional extra of `escale-core` (`barcodes`),
  imported lazily: without them the reader is `None` and the action keeps the file in
  the Inbox, as on a phone.
- A PDF page is rendered with `pdftoppm` (poppler, on GNOME systems) in a subprocess,
  not PyMuPDF (AGPL).
- The content goes to `reservedTicket.ticketToken` with KItinerary's prefix (`qrCode:`,
  `aztecCode:`, `pdf417:`…, the `…bin:` base64 forms for binary content), which
  `tickets.parse_token` already reads. The image itself is not kept.
- Several codes in one picture: the user picks one. None: "No barcode found", nothing
  changes.
- On a phone, until S026b: there is no decoder yet (no `zxing-cpp` wheel for Android).
  "Add barcode" keeps the picture in the Inbox (S025c), for Escale on Linux.
- The decoder is local: no network.

## Acceptance Criteria

### Scenario: A screenshot of a QR code

* **Given** a train reservation without a ticket
* **When** the user adds a barcode from a picture of a QR code
* **Then** the full-screen ticket shows that QR code

### Scenario: A boarding pass PDF

* **Given** a flight reservation without a ticket
* **When** the user adds a barcode from a PDF holding a PDF417 boarding pass code
* **Then** the full-screen ticket shows that PDF417 code

### Scenario: Nothing recognised

* **Given** a picture without any barcode
* **When** the user picks it
* **Then** Escale says no barcode was found and changes nothing

## Notes

- Split from S026 on 2026-12-07, along investigation #90's findings.
- Checked on 2026-12-07 in the dev container, on generated codes only (no real ticket
  or photo):
  - `zxing-cpp` 3.2.1 from PyPI decoded a PDF417 and an Aztec code holding the same
    IATA boarding pass text, a QR code, and the Aztec code rotated by 12° and shrunk;
  - a PDF holding the PDF417 code: `pdftoppm -r 150 -png` then `zxing-cpp` found it;
  - `kitinerary-extractor` 5.24.5 given the PNG of the code made a `FlightReservation`
    with its `ticketToken` (so a picture of a boarding pass can already be imported as
    a booking). Given the PDF (an image with no text), and a museum QR code, it found
    nothing. A venue's QR code holds no booking: only "Add barcode" can keep it.
- Not checked: photos of real tickets taken at an angle, or real UIC 918.3 rail tickets.
- 2026-12-07: split validated by the maintainer ("Oui je valide").
- 2026-12-07: "Add barcode" in the editor of a new event (S031a) moved to S026b, whose
  museum scenario needs it; this story covers a booking that already exists.
- Delivered in 0.84.0. `pdftoppm` renders at 200 dpi; one page or picture may give the
  same code twice, kept once. Codes the full-screen ticket cannot draw yet (Data
  Matrix, 1D codes other than Code 128) are left out: the picture is not kept, so they
  would be lost behind an empty ticket. A picture holding only such a code gets "No
  barcode found".
