---
id: S043d
title: "From home to the first train, and back"
epic: live
depends_on: [S042a, S043a, S043c]
status: done
bdd: true
adr: [14]
updated: "2026-12-28"
---

## User story

> **As a** traveller, **I want** to see in my trip how to get from home to my first
> train and from my last one back home, **so that** I know when to leave the house.

## Technical description

- With a home place (S043c), the trip's timeline gets a transfer card before its first
  train or bus ("From home") and after its last ("Home"). Flights and ferries come later.
- A card shows when to leave, how long it takes and its lines (walk, metro, tram, bus,
  local train), and "Get There" (S043a). "From home" arrives 10 minutes before the
  departure; "Home" leaves when the train arrives.
- Asked through the journey planner port (ADR-0014): the query grows to two points, an
  "arrive by" time and the local modes; the walks are kept as rides of their own. The
  same `Gated(Cached(Limited(…)))` composition: nothing asked while "Live trains from
  Transitous" is off, and then the card offers only "Get There"; at most once per trip
  shown and per two minutes.
- Fetched when the trip is shown, as live trains are (S040b), never while it is drawn.

## Acceptance Criteria

### Scenario: From home to the station

* **Given** a home place and a train at 10:12 from Paris Gare de Lyon
* **When** the trip is shown with "Live trains from Transitous" on
* **Then** a "From home" card before the train says when to leave, early enough to be at the station by 10:02

### Scenario: Back home

* **Given** a home place and a last train arriving at 19:40 at Paris Gare de Lyon
* **When** the trip is shown with "Live trains from Transitous" on
* **Then** a "Home" card after the train says how long the way home takes

### Scenario: Transitous off

* **Given** a home place and "Live trains from Transitous" off
* **When** the trip is shown
* **Then** the "From home" card offers "Get There" only, and nothing is asked

## Notes

- 2026-12-28 (proposed): split from S043b, which went past ~300 lines of code
  (a query by points and arrival time, walks and local lines in the domain, an
  asynchronous card in the timeline, for both ends and for between places). This one is
  the home ends; S043e the places in between.
- 2026-12-28 (todo): the split validated by the maintainer ("Je valide le découpage").
- 2026-12-28 (done): `escale_core.transfers` finds the ends (`home_ends`) and asks the
  port (`transfer`). The planner's query grew `arrive_by` and the `local` mode
  (MOTIS's `TRANSIT`, `arriveBy=true`, checked on api.transitous.org: rue de Rivoli to
  Gare de Lyon answers walk, metro 1, walk in 10 minutes, and the walk all the way, 26
  minutes, in `direct`, kept as a journey too); a walk is a ride of its own, and a
  ride carries its kind (metro, tram, bus, ferry, train), said in the user's language
  at display ("Metro 1", "Métro 1"). An end more than 50 km from home (a one-way trip's
  arrival in another town) has no card; nor does a station without its point. The
  ways are asked once per trip and home place, again only after a failure or once
  the source is turned on: two requests, within ADR-0014's cache and limit. "Get There"
  opens the directions to the station, or home.
