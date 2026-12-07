---
id: S025c
title: "Android inbox read by the Linux app"
epic: import
depends_on: [S025b, S009a]
status: done
bdd: true
updated: "2026-12-07"
adr: [9]
released_in: "0.82.0"
---

## User story

> **As a** traveller on my phone, **I want** a ticket PDF I share to Escale kept until
> my Linux computer reads it, **so that** nothing is lost while the phone has no
> extractor.

## Technical description

- A file the phone cannot read (PDF, e-mail) goes to an "Inbox": kept on the phone and
  put in the user's Nextcloud, in `Escale/inbox/<file name>`: a plain folder, so the
  files can also be opened there by hand (a later import by hand, or by another tool).
  A name already taken there gets " (2)", " (3)"…
- Where the Inbox is shown: a card at the top of the My trips page, only while it holds a
  file ("Inbox · 2"). It opens a sheet listing the files; each can be removed (from
  the device and the Nextcloud), and on Linux imported.
- The Linux app lists `Escale/inbox/` at each sync. "Import" fetches the file and shows
  the usual confirmation sheet; once the booking is saved, the file is deleted from the
  server. A file Escale cannot read stays in the Inbox.
- A file deleted from the server (imported on Linux, removed by hand) leaves every
  device's Inbox at its next sync.
- Layers: `escale_core.inbox` (`Inbox`: the device's files and what the server holds,
  its sync run), `Sync` (runs it after the rail cards), the shell (share and file
  chooser on a phone, the card and its sheet).

## Acceptance Criteria

### Scenario: Share a ticket on Android

* **Given** a ticket PDF in a mail app on Android
* **When** the user shares it to Escale
* **Then** the file is listed in the Inbox as "waiting for import on Linux"

### Scenario: The file reaches the Nextcloud

* **Given** a ticket PDF shared to Escale on Android, with a Nextcloud account
* **When** Escale syncs
* **Then** the file is in the Nextcloud's "Escale/inbox" folder

### Scenario: Imported on Linux

* **Given** a ticket PDF in the Nextcloud's inbox, and Escale on Linux
* **When** the user imports it from the Inbox and confirms
* **Then** the booking is saved
* **And** the file is no longer in the Nextcloud's inbox

### Scenario: A file Escale cannot read stays

* **Given** a file in the Nextcloud's inbox that the extractor cannot read, and Escale on Linux
* **When** the user imports it from the Inbox
* **Then** the file is still in the Inbox

### Scenario: Removing asks first

* **Given** a file in the phone's Inbox, sent to the Nextcloud
* **When** the user taps its bin, then "Remove"
* **Then** the file is gone from the Inbox and from the Nextcloud

### Scenario: Gone from the phone once imported

* **Given** a ticket PDF sent from the phone's Inbox to the Nextcloud
* **When** it is deleted from the Nextcloud's inbox, and the phone syncs
* **Then** the phone's Inbox is empty

## Notes

- Split from S025b on 2026-12-03 (the original S025b criterion).
- 2026-12-06: validated by the maintainer ("les stories en attente").
- 2026-12-07, the maintainer on where the Inbox is shown: "option 1" (a card at the top
  of the My trips page, shown only when not empty; not a fourth tab, not the
  preferences). Done now, while extraction on the phone is studied (#134): "ça pourra
  toujours servir si linux non plus ne peut pas extraire, j'aurai les documents
  quelque part pour un éventuel import à la main ou via llm". Hence the flat
  `Escale/inbox/` folder with the files' own names, rather than the documents'
  `<sha256>/` layout first written here (also: `list_files` lists no subfolder).
- 2026-12-07, delivered in 0.82.0: `escale_core.inbox` (`Inbox`: its state in
  `inbox.json` — local, sent, remote, removed —, `add`, `remove`, `fetch`, `sync`),
  run by `Sync` after the rail cards; `inbox_view` (card, sheet, "kept" sheet). On a
  phone, a shared or chosen file that is not an `.itinerary` goes to the Inbox
  (without an Inbox, the S025b sheet as before). On Linux the card is the way in, not a
  sheet popping up at each sync: "Import" opens the usual confirmation, and the file
  is removed once the booking is added (`open_file`'s `on_imported`). The bin asks
  first, in the row itself ("Remove from this device and your Nextcloud?", Cancel or
  Remove), as removing a card does (S055a): the maintainer asked for a confirmation. Demo views `my-trips-inbox`, `inbox-sheet`,
  `inbox-remove`, `inbox-phone`, `inbox-kept`; how-to `share-to-escale-on-android.md`; SPEC § Documents.
  Not checked on a device: a real share on Android, a real Nextcloud's listing.
- 2026-12-07: about 450 lines of production code, over the ~300 budget; the maintainer
  chose one PR rather than a split ("une seule PR"), validated the screens, and asked
  for a confirmation on the bin ("si tu as un moyen élégant").
