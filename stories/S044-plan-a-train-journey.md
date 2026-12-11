---
id: S044
title: "Plan a train journey"
epic: live
depends_on: [S042a, S042b]
status: todo
estimate: M
bdd: true
updated: "2026-12-10"
adr: [14]
---

## User story

> **As a** traveller, **I want** to search a connection and add it to a trip before
> buying, **so that** I can plan with Escale, not only record.

## Technical description

- **Plan a Journey…** in the trip's menu and in **Add**: from, to (stations found by
  name as the user types), the day and the time to leave after. Pre-filled from the
  trip: from the last arrival before the chosen day, to the next place after it.
- The search goes through the journey planner port (ADR-0014) and its composition
  (source gate, cache, limit): Escale has no engine of its own. Station search is a
  second method of the port (`stations(text)`), Transitous's `geocode` in its adapter.
- The results are S042a's sheet; **Add to Trip** puts the picked journey in the trip as
  planned bookings, as S042b does, without replacing anything.
- Importing the ticket later replaces the planned booking it matches (same kind, same
  train or bus number, same departure day and station): the planned one goes, the
  ticket's booking takes its place in the trip.
- Not in this story: the current location as a start (a location permission and a
  reverse geocode: later, with S043 if wanted).

## Acceptance Criteria

### Scenario: Plan a train

* **Given** a trip to Lyon on 9 December
* **When** the user plans a journey from Paris Gare de Lyon to Lyon Part-Dieu and adds
  the 09:00 train
* **Then** the trip shows that train as planned

### Scenario: Planned then bought

* **Given** a planned train Paris → Lyon at 10:00
* **When** the matching ticket is imported
* **Then** the planned segment becomes the booked one

## Notes

- Proposed 2026-11-25 to bring Escale close to KDE Itinerary on Android (gap review
  against apps.kde.org/itinerary and its release notes).
- 2026-12-10: validated by the maintainer ("je valide S044 et S043 et S57, relis-les
  d'abord"); re-read to build on S042a/S042b and ADR-0014: the four-screen mockup flow
  became one form and S042a's sheet; the current location is left for later.
- 2026-12-11: put aside by the maintainer ("on la zappe") before it was split; kept
  `todo` for later.

