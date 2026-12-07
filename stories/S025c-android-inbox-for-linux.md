---
id: S025c
title: "Android inbox read by the Linux app"
epic: import
depends_on: [S025b, S009a]
status: todo
estimate: M
bdd: true
updated: "2026-12-06"
adr: [9]
---

## User story

> **As a** traveller on my phone, **I want** a ticket PDF I share to Escale kept until
> my Linux computer reads it, **so that** nothing is lost while the phone has no
> extractor.

## Technical description

- A file the phone cannot read (PDF, e-mail) goes to an "Inbox": kept on the phone and
  put in the user's Nextcloud (`Escale/inbox/<sha256>/`, the documents' layout).
- The Linux app imports the inbox at its next sync, with the usual confirmation sheet,
  then empties it on the server.

## Acceptance Criteria

### Scenario: Share a ticket on Android

* **Given** a ticket PDF in a mail app on Android
* **When** the user shares it to Escale
* **Then** the file is listed in the Inbox as "waiting for import on Linux"

## Notes

- Split from S025b on 2026-12-03 (the original S025b criterion).
- 2026-12-06: validated by the maintainer ("les stories en attente").
