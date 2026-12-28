---
id: S043e
title: "Between two places of a trip"
epic: live
depends_on: [S043d]
status: done
bdd: true
adr: [14]
updated: "2026-12-28"
---

## User story

> **As a** traveller, **I want** to see how to get from the station to my hotel, and
> from the hotel to my next train, **so that** each change of place in my trip has its
> way and its time.

## Technical description

- Between two consecutive elements of a trip in different places (more than about
  300 m apart, both with coordinates): a station and a hotel, a hotel and a station, a
  station and an event's venue, the timeline gets a transfer card, as S043d's.
- After an arrival, the card leaves at the arrival time; before a departure, it arrives
  10 minutes ahead of it; before a check-in or an event, it arrives at its time.
- Same port, same limits and same gate as S043d; with the source off, only "Get There".

## Acceptance Criteria

### Scenario: From the station to the hotel

* **Given** a train arriving at London St Pancras at 09:30 and a stay at The Hoxton, Holborn the same day
* **When** the trip is shown with "Live trains from Transitous" on
* **Then** a transfer card between them says how to get from the station to the hotel

## Notes

- 2026-12-28 (proposed): split from S043b with S043d, which brings the planner query
  and the card; this one only finds the places in between.
- 2026-12-28 (todo): the split validated by the maintainer ("Je valide le découpage").
- 2026-12-28 (done): `transfers.between_ends` lines the trip's elements up as the
  timeline does (a train or bus, a stay's check-in and its check-out, an event or a
  table) and keeps the consecutive pairs more than 300 m apart, both with points. When
  the next element is a departure, the way arrives 10 minutes ahead of it; else after
  an arrival it leaves at its time; else it arrives at the next element's start. None
  leads back to a check-out: the way back to the hotel after dinner has no time to go
  by. No home place is needed. The card reads "London St Pancras → The Hoxton,
  Holborn" and sits just before the element it leads to. Each way is one request, as
  S043d's (the London demo trip: four), within ADR-0014's limit of six a minute; past
  it, a card says Transitous does not answer and is asked again at the next load.
