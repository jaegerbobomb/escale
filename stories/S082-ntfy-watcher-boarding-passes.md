---
id: S082
title: "Boarding pass changes through ntfy"
epic: live
depends_on: [S041b, S057]
status: proposed
estimate: M
bdd: true
updated: "2026-12-10"
adr: [16]
---

## User story

> **As a** traveller who keeps Escale closed, **I want** my phone to be told when the
> airline moves my gate or my boarding time, **so that** I learn it in time.

## Technical description

- `escale-watch` (S041b, ADR-0016) also asks the issuers of the user's updatable passes
  for newer versions (S045a), within the same window as a flight, every 15 minutes, and
  tells what moved (S041a's `pass_news`) to the ntfy topic.
- A newer pass is read by `kitinerary-extractor`: the watcher's image ships it, as the
  Linux package does (S057's investigation decides how).
- The passes come from the user's Nextcloud files (S055), as on another device.

## Acceptance Criteria

### Scenario: Gate change, the app closed

* **Given** the watcher running and an updatable boarding pass for today's flight
* **When** the airline's newer pass moves the gate to K40
* **Then** the user's ntfy topic receives "Gate now K40"

## Notes

- Split from S041b on 2026-12-10 (proposed): boarding passes need the extractor in the
  watcher. First drafted as S081, renumbered S082 at the maintainer's request when S081
  went to the API story. To validate; low priority, as S041b.
