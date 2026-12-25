---
id: S038
title: "Show whether a segment is tracked"
epic: live
depends_on: [S010b, S039, S040a]
status: done
released_in: 0.70.0
bdd: true
updated: "2026-12-25"
---

## User story

> **As a** traveller, **I want** to see on each segment whether it is followed live, and why not, **so that** a grey button never leaves me guessing.

## Technical description

- Per segment: "Live" when a source covers it (Transitous for trains and buses), else "Not tracked" with the reason (flight in v1, line not covered, source off, offline).
- "Refresh" refreshes tracked segments (updatable passes: S045, later); disabled with its reason when there is nothing to refresh (agreed 2026-11-24).
- Shown in a train's, bus's or flight's detail as a "Live data" row; "Refresh" is in
  the header bar of a trip (the Current tab or a trip opened from My trips). The trip on
  screen is asked when it is shown, while the source is on (S040a), for its trains and
  buses not over yet.

## Acceptance Criteria

### Scenario: An imported flight

* **Given** a flight segment
* **Then** it shows "Not tracked: flights are not followed yet"

### Scenario: Nothing to refresh

* **Given** a trip with only a flight and a hotel
* **Then** "Refresh" is disabled and says why

## Notes

- Proposed 2026-11-25 to bring Escale close to KDE Itinerary on Android (gap review against apps.kde.org/itinerary and its release notes).
- 2026-12-02: approved by the maintainer ("Ok pour lancer s38 et s40"), done on S040a.
- 2026-12-25 (fix, red → green `test_a_late_train_is_followed_until_it_really_arrives`):
  "not over yet" counts from the expected arrival Transitous gave, not the booked one.
  A train 50 min late was dropped 30 min after its booked arrival, 20 min before it
  arrived, and its delay was no longer shown (reported by the maintainer). Still not
  covered: a trip made of that train alone stops being "current" at its booked arrival.
