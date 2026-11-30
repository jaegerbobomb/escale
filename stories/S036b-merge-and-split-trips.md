---
id: S036b
title: "Merge and split trips"
epic: browse
depends_on: [S036a]
status: todo
estimate: M
bdd: true
updated: "2026-11-30"
---

## User story

> **As a** traveller, **I want** to merge two trips or split one, **so that** the
> automatic grouping never traps me.

## Technical description

- A trip's menu: **Merge with the next trip**, **Merge with the previous trip**,
  **Split before…** (a booking). The choice is stored per booking, as S036a's name
  (an explicit trip id in `X-ESCALE-TRIP`), and grouping follows it before its own
  rules; it syncs.

## Acceptance Criteria

### Scenario: Split

* **Given** a trip with an outbound and a return two weeks later
* **When** the user splits before the return
* **Then** there are two trips, and a new import does not merge them back

### Scenario: Merge

* **Given** two trips a week apart
* **When** the user merges the first with the next
* **Then** there is one trip

## Notes

- Split from S036 on 2026-11-30.
