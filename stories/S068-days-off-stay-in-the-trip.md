---
id: S068
title: "Days without bookings stay in the trip"
epic: browse
depends_on: [S010a]
status: todo
estimate: S
bdd: true
updated: "2026-11-29"
---

## User story

> **As a** traveller, **I want** a trip to stay one trip when it has a day or two
> without any booking, **so that** a free day in the middle of a holiday does not cut it
> in two.

## Technical description

- Today (S010a) a trip that began with a departure waits for the way back (up to 30
  days), whatever the gaps; but a trip that began otherwise (a stay booked first, a
  trip whose departure is not in Escale) closes after **one day** without bookings.
- KDE Itinerary (`tripgroupmanager.cpp`) has no time gap at all: it follows the
  places (one booking's arrival is the next one's departure, or the same city), and
  stops at 20 days or 30 elements, or when back at the start.
- Escale does the same where it can:
  - a booking in the **same city** as where the trip is (the last arrival, or the
    last stay's town) joins the trip, whatever the gap, within the trip's limit;
  - a booking elsewhere joins it after a gap of up to **3 days** (two free days
    between a check-out and the next booking), instead of 1;
  - the longest trip goes from 30 to **20 days**, as in KDE Itinerary.
- Splitting or merging by hand stays S036 (validated): this story only makes the
  automatic grouping wrong less often.

## Acceptance Criteria

### Scenario: Two free days in the same town

* **Given** a hotel in Lyon from 3 to 5 July and a concert in Lyon on 8 July
* **When** the reservations are grouped
* **Then** they form one trip "Lyon"

### Scenario: A free day between two towns

* **Given** a hotel in Lyon from 3 to 5 July and a hotel in Annecy from 7 to 9 July
* **When** the reservations are grouped
* **Then** they form one trip

### Scenario: A week apart stays apart

* **Given** a hotel in Lyon from 3 to 5 July and a hotel in Lille from 12 to 14 July
* **When** the reservations are grouped
* **Then** they form two trips

## Notes

- Asked by the maintainer on 2026-11-29 while trying the APK ("je peux faire un voyage
  avec un ou deux jours off donc sans info").
- KDE Itinerary's constants read in `src/app/tripgroupmanager.cpp`
  (`MaximumTripDuration = 20` days, `MaximumTripElements = 30`); its location
  matching (`LocationUtil::isSameLocation`, city level) is approximated by the town of
  the address or the station name.
- 2026-11-29: validated by the maintainer (`todo`).
