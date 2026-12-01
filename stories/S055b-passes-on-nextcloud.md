---
id: S055b
title: "Passes & programs on Nextcloud"
epic: comfort
depends_on: [S055a, S009a]
status: todo
estimate: S
bdd: true
adr: [12]
updated: "2026-12-01"
---

## User story

> **As a** traveller with several devices, **I want** my rail cards on each of them,
> **so that** a card added on the computer is on the phone at the ticket check.

## Technical description

- Each card is also a file in the user's Nextcloud: `Escale/programs/<id>.json`, the
  same JSON as on the device, named as in KDE Itinerary's export (ADR-0012). The calendar is for what has a date; a card is not
  an event.
- A sync run sends the cards the server lacks, takes the ones the device lacks, and
  removes on the server a card removed on the device (and the other way round, through
  a list of removed ids kept on the device until the server has them gone).
- Offline or without an account, the cards stay on the device and go at the next run.

## Acceptance Criteria

### Scenario: A card added on the computer

* **Given** a rail card imported on the computer and synced
* **When** the phone syncs
* **Then** the card is in its Passes & programs

### Scenario: A card removed

* **Given** a card on both devices
* **When** it is removed on one and both sync
* **Then** it is gone from the other and from the server

## Notes

- Split from S055 on 2026-12-01 (the maintainer's choice: device + Nextcloud).
