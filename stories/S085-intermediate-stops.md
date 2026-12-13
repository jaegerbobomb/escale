---
id: S085
title: "Intermediate stops of a train or a bus"
epic: live
depends_on: [S040a]
status: done
bdd: true
updated: "2026-12-13"
---

## User story

> **As a** traveller on a train, **I want** to see the stops between my departure and my
> arrival, with their times, **so that** I know where I am and when I get off.

## Technical description

- On a train's or bus's detail, **Stops**: the stops between the booked departure and
  arrival, each with its time (struck through and the expected one when late, as on the
  timeline) and its platform when known; the stops already passed dimmed.
- From Transitous's `trip` endpoint, which S040a already asks for a followed train
  (`intermediateStops` of its leg): no extra request while the train is followed; asked
  once when the detail opens otherwise. Gated by "Live trains from Transitous": off, the
  section says so.
- Not in this story: the stops on a map.

## Acceptance Criteria

### Scenario: The stops of a train

* **Given** a followed TGV 6613 from Paris Gare de Lyon to Lyon Part-Dieu
* **When** the user opens its detail
* **Then** it lists Le Creusot-TGV between them, at 13:12, platform 3

### Scenario: Live trains off

* **Given** the "Live trains from Transitous" source is off
* **When** the user opens a train's detail
* **Then** the stops section says live trains are off, and nothing is asked

## Notes

- 2026-12-11 (proposed): from the inventory of KDE Itinerary's features (its journey
  sections show the stops). To validate.
- 2026-12-13 (todo): validated by delegation (night mode). The first scenario now uses
  the answer Transitous gave for TGV 6613 on 2026-12-02 (the S040a fixture), not a
  made-up Marseille train: one stop, Le Creusot-TGV, between Paris and Lyon Part-Dieu.
  A stop's time is its arrival, else its departure. Asked once when the detail opens
  only when the train has no live data yet; the answer then serves the timeline too.
