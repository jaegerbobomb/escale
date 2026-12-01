---
id: S049
title: "Country change card"
epic: comfort
depends_on: [S010b]
status: split
bdd: true
updated: "2026-12-01"
---

## User story

> **As a** traveller crossing a border, **I want** a card telling me what changes, **so that** I am not caught out by plugs, currency or driving side.

## Technical description

- Card between segments when the country changes: currency (with a converter, KDE 2025; rates opt-in), power plugs, driving side, time zone.
- Rewrite of `KItinerary::CountryInformation` as a local table (vision).

## Acceptance Criteria

### Scenario: Paris to London

* **Given** a train Paris → London
* **Then** a card before arrival says: GBP, plug type G, drive on the left, -1 h

## Notes

- Proposed 2026-11-25 to bring Escale close to KDE Itinerary on Android (gap review against apps.kde.org/itinerary and its release notes).
- 2026-12-01: split during the night the maintainer delegated ("tu peux enchaîner sur
  d'autres épiques et les passer en todo si tu le sens"): **S049a** the card, from a
  local table, and **S049b** the currency converter, whose rates need the network
  (S039, investigation #9). The time zone part is S050's clock row, already there.
