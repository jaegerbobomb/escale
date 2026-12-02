---
id: S040b
title: "Delays, platforms and cancellations on the timeline"
epic: live
depends_on: [S040a, S038]
status: todo
estimate: M
bdd: true
updated: "2026-12-02"
---

## User story

> **As a** train traveller, **I want** my timeline to show delays, cancellations and
> platform changes, **so that** I know before the station board does.

## Technical description

- The live data of S040a on the cards (S010c): a delay as the scheduled time struck
  through and the expected one in red; a changed platform; a cancelled train as a
  disruption card.
- Asked while the trip is current and the app runs, about every 2 minutes for a train
  within the next hours, and on "Refresh" (S038); no background service in v1.

## Acceptance Criteria

### Scenario: Delay

* **Given** a tracked train due at 10:12
* **When** Transitous reports +15 min
* **Then** the card shows 10:12 struck through and 10:27

### Scenario: Cancellation

* **Given** a tracked train
* **When** the train is reported cancelled
* **Then** the card switches to the disruption density with "Find alternatives"

## Notes

- Split from S040 on 2026-12-02 (the original S040 criteria).
