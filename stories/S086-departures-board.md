---
id: S086
title: "Departures from a station"
epic: live
depends_on: [S040a]
status: proposed
estimate: M
bdd: true
updated: "2026-12-11"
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

* **Given** a train from Paris Gare de Lyon at 10:12
* **When** the user opens "Departures"
* **Then** it lists the departures from Paris Gare de Lyon from 10:12, with their
  platforms

### Scenario: Live trains off

* **Given** the "Live trains from Transitous" source is off
* **Then** "Departures" says live trains are off, and nothing is asked

## Notes

- 2026-12-11 (proposed): from the inventory of KDE Itinerary's features (its departure
  query page). To validate.
