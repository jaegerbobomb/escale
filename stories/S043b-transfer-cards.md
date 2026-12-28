---
id: S043b
title: "Transfer cards between places"
epic: live
depends_on: [S042a, S043a, S043c]
status: split
bdd: true
updated: "2026-12-27"
adr: [14]
---

## User story

> **As a** traveller, **I want** to see how to get from home to the station and from the
> station to the hotel in my timeline, **so that** the whole door-to-door journey is
> there, with its times.

## Technical description

- The home place is S043c's.
- Transfer cards in the timeline: before the first segment of a trip (from home), after
  the last (to home), and between two segments in different places (a station and a
  hotel). Each shows the leaving time, the length, the lines (walk, metro, bus, tram)
  and "Get There" (S043a).
- Asked through the journey planner port (ADR-0014), with local transport modes added
  to its query: Transitous today, gated by "Live trains from Transitous", cached and
  limited like S042a. Nothing is asked while the source is off: the cards then offer
  only "Get There".

## Acceptance Criteria

### Scenario: To the station

* **Given** a home place and a train at 10:12 from Paris Gare de Lyon
* **Then** a transfer card before the train proposes a way from home, leaving early
  enough

## Notes

- Split from S043 on 2026-12-10 at the maintainer's choice ("les deux"). Validated
  with it.
- Proposed 2026-11-25 (as S043) to bring Escale close to KDE Itinerary on Android.
- 2026-12-27: the home place moved to S043c (proposed), so that this story is the
  transfer cards only; to validate with S043c.
- 2026-12-27: the narrower scope validated with S043c by the maintainer.
- 2026-12-28 (split): past ~300 lines of code (a query by points and arrival time, walks
  and local lines in the domain, an asynchronous card in the timeline, at both ends and
  between places). Split into S043d (from home to the first train, and back) and S043e
  (between two places of a trip), validated by the maintainer.
