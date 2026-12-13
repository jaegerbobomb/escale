---
id: S086
title: "Departures from a station"
epic: live
depends_on: [S040a]
status: done
bdd: true
updated: "2026-12-13"
---

## User story

> **As a** traveller in a station, **I want** to see the next departures from it, **so
> that** I find my train's platform or another train if mine is gone.

## Technical description

- **Departures** on a train's or bus's detail, for its departure station: the next
  departures from the booked time (or now), each with its time (and delay), line or
  train number, direction and platform; cancelled ones marked.
- From Transitous's `stoptimes` endpoint (S040a already uses it to find a train),
  through a port of its own next to the journey planner's (ADR-0014): gated by "Live
  trains from Transitous", cached and limited the same way.
- Not in this story: picking a departure into the trip (S042b does that for a journey).

## Acceptance Criteria

### Scenario: The board

* **Given** a train from Paris Gare de Lyon at 11:52
* **When** the user opens "Departures"
* **Then** it lists the departures Transitous gives from 11:52, TGV INOUI 6613 on platform 13

### Scenario: Live trains off

* **Given** the "Live trains from Transitous" source is off
* **When** the user opens "Departures"
* **Then** it says live trains are off, and nothing is asked

## Notes

- 2026-12-11 (proposed): from the inventory of KDE Itinerary's features (its departure
  query page). To validate.
- 2026-12-13 (todo): validated by delegation (night mode). The first scenario uses the
  answer Transitous gave at Paris Gare de Lyon on 2026-12-02 (the S040a fixture), not a
  made-up 10:12 train. The board's questions count in the journey planner's budget
  (six a minute for both, `Limited.take`), since both ask Transitous. "Direction" is
  MOTIS's `headsign`: for the RER it is a mission code ("QIWI"), not a terminus, and
  for the TGVs it is empty in that answer. Departures before the question's time are
  left out, unless late enough to leave after it.
- Size: about 300 lines of production code, a third of them docstrings and the demo
  board for the screenshots; kept in one story rather than split, said in the PR.
