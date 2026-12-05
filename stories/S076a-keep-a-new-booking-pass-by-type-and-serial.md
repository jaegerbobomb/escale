---
id: S076a
title: "Keep new booking passes by type and serial"
epic: import
depends_on: [S003, S009a, S055c]
status: done
estimate: M
bdd: true
updated: "2026-12-05"
released_in: "0.78.0"
---

## User story

> **As a** traveller with a boarding pass in Apple Wallet format, **I want** Escale to
> keep it as the pass of that booking, as KDE Itinerary does, **so that** a newer version
> of the same pass replaces the old one, and the pass can be updated (S045).

## Technical description

- On import of a `.pkpass` that holds bookings, Escale reads `pass.json` (`zipfile`, as
  S055c does): `passTypeIdentifier`, `serialNumber`. Each booking gets
  `pkpassPassTypeIdentifier` and `pkpassSerialNumber` when the extractor did not set
  them (KItinerary's generic pkpass extractor is believed to set them: not checked on
  a real boarding pass). Whether the pass is updatable (`webServiceURL` and
  `authenticationToken` present) is read from the kept file (`pkpass.updatable`), for
  S045, rather than copied into the booking.
- The document's id is `pkpass://<passTypeId>/<serial>` (SPEC.md § Documents) instead of
  the SHA-256 of the file. On the device the file is kept as
  `passes/<passTypeId>/<serial>.pkpass`; on Nextcloud as
  `Escale/passes/<passTypeId>/<serial>.pkpass` (the download no longer checks a hash
  for such an id).
- Importing a pass with the same type and serial replaces the stored file; the booking
  is the same booking (the one naming that pass, of the same type and travellers, even
  when its time changed), keeps its id and the user's edits, and takes the extractor's
  new values for what the user did not edit: a three-way merge of the JSON-LD, the old
  version's extraction being the base. The newer file goes to Nextcloud again.
- Re-importing the same version of a pass changes nothing.
- New imports only. What is already stored is S076b.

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

### Scenario: The pass reaches the other devices

* **Given** a boarding pass imported on this device, with Nextcloud connected
* **When** another device syncs
* **Then** it opens the pass from `Escale/passes/pass.com.example.air/AB123.pkpass`

## Notes

- Split from S076 on 2026-12-04 (proposed): the id and storage change touches the
  importer, both stores, the documents' sync and the ticket view; over ~300 lines with
  S076b.
- 2026-12-04: split validated by the maintainer ("ok split S076").
- 2026-12-05: Escale keeps no record of which fields the user edited, so the edits are
  found by extracting the old version of the pass again (the base of the merge). Where
  the old version cannot be read again, the newer pass's values win. An export
  (S052) leaves booking passes out of `documents/` until S076b writes them under
  `passes/`.
