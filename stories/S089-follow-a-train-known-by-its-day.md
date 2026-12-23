---
id: S089
title: "Follow a train known only by its day"
epic: live
depends_on: [S040a, S080]
status: proposed
estimate: S
bdd: true
updated: "2026-12-23"
---

## User story

> **As a** traveller whose ticket gives the train's number and day but no time, **I
> want** Escale to find that train in Transitous, **so that** I get its times, platform
> and delays like any other train.

## Technical description

- A train or a bus with KItinerary's `departureDay` and no `departureTime` (S080) is
  matched by its **number** over that day at its departure stop: `stoptimes` from the
  day's start at the stop (its local midnight), long-distance modes first
  (`HIGHSPEED_RAIL,LONG_DISTANCE,NIGHT_RAIL`), then every train (`RAIL`), 100 departures
  a page, following MOTIS's `nextPageCursor` while the day lasts, at most 4 requests in
  all. The first departure of that day whose number is the booking's is the train; it is
  then followed as S040a does (`trip`, one request per refresh).
- Once found, the card and the detail show Transitous's times for it (the booked day
  stays the booking's): its departure and arrival, then its delays as for any train.
  Nothing is written to the booking.
- Without a number there is nothing to match on: "Not tracked: no departure time"
  instead of "Transitous does not know this train", which was said wrongly.
- Not in this story: writing the times found into the booking.

## Acceptance Criteria

### Scenario: A TGV known by its day

* **Given** a booking for TGV 8905 from Paris Montparnasse on 23 December, with no time
* **When** Escale asks Transitous for live trains
* **Then** the train is followed, leaving at 17:34

### Scenario: No number, no time

* **Given** a train booked for a day, with neither a time nor a number
* **When** Escale asks Transitous for live trains
* **Then** its detail says it is not tracked as it has no departure time, and nothing is asked

## Notes

- 2026-12-23 (proposed): reported by the maintainer on a real booking (an SNCF ticket
  whose KDE Itinerary export has `departureDay` and `trainNumber` but no time). Escale
  said "Transitous does not know this train"; Transitous does know it: on 2026-12-23 its
  `stoptimes` at Gare Montparnasse (long-distance modes, 100 results from 23:00 UTC the
  day before) list TGV INOUI 8905 leaving at 16:34 UTC. With `RAIL` only, 200 results
  ended at 05:35 UTC (RER and Transilien first): hence the long-distance modes first.
  The fixture for the tests is to be recorded from that answer, without the traveller's
  data. To validate.
