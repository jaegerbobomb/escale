---
id: S089
title: "Follow a train known only by its day"
epic: live
depends_on: [S040a, S080]
status: done
bdd: true
updated: "2026-12-24"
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
- Once found, its **empty times are filled in** from Transitous's timetable: the
  booking gets the departure and arrival times (at each station's own offset) it lacked,
  and becomes a booking like any other: its card shows them, its calendar event is
  written again with them, and it is followed live by its time from then on. Times the
  booking has are never changed; the booked day stays.
- Without a number there is nothing to match on: "Not tracked: no departure time"
  instead of "Transitous does not know this train", which was said wrongly.

## Acceptance Criteria

### Scenario: A TGV known by its day

* **Given** a booking for TGV 8905 from Paris Montparnasse on 23 December, with no time
* **When** Escale asks Transitous for live trains
* **Then** the train is followed, and its booking gets 17:34 from Paris and 20:34 at Saint-Nazaire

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
- 2026-12-23 (todo): validated by the maintainer, who added: "ça devrait pré-remplir
  aussi les horaires s'ils sont vides". The times found are written into the booking
  (they were left out in the proposal). The day's search starts at 22:00 UTC the day
  before (local midnight in Western Europe) and keeps the departures whose local date,
  by MOTIS's `tz`, is the booked day; a stop far east of Europe could miss its earliest
  departures (not handled).
- 2026-12-24 (fix): once the day was over the refresh no longer followed the train, and
  opening its detail asked Transitous (S085) without filling its times. Now that answer
  fills them too, as the maintainer asked. Red → green test:
  `test_opening_the_detail_after_its_day_fills_the_times`.
