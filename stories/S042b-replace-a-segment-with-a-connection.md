---
id: S042b
title: "Put an alternative connection in the trip"
epic: live
depends_on: [S042a]
status: done
bdd: true
updated: "2026-12-09"
released_in: 0.88.0
adr: [14]
---

## User story

> **As a** traveller who picked another connection, **I want** it in my trip in place of
> the old one, **so that** my timeline stays true.

## Technical description

- In the sheet of S042a, a journey can be picked, then **Use This Connection**.
- Each train or bus of the picked journey becomes a planned booking
  (`reservationStatus: ReservationPending`, no ticket), in the trip of the old one, with
  the old one's travellers. A walk, a tram or a metro between two stations is not a
  booking.
- The old booking is kept, with its ticket and reference (for a refund or a
  compensation claim): `reservationStatus: ReservationCancelled`, which KDE Itinerary
  reads, and `"escaleReplaced": true`, which only Escale reads. On the timeline it is a
  compact, struck-out row marked "Replaced", never the next one; no "Find another
  connection…" any more. If KDE Itinerary drops the Escale field, it shows the booking
  cancelled.
- The same for a cancelled train and for a missed connection.
- The planned connection and the old booking's new status sync to the calendar like any
  change (S007, S008a).

## Acceptance Criteria

### Scenario: Replace a cancelled train

* **Given** a cancelled train
* **When** the user picks an alternative
* **Then** the timeline shows the new connection as planned
* **And** the old train as replaced

### Scenario: Replace a missed connection

* **Given** a train the user will miss
* **When** the user picks an alternative from its detail's menu
* **Then** the old train is marked cancelled and replaced, and is not the next segment

## Notes

- Split from S042 on 2026-12-07 (proposed), to validate.
- Question for the maintainer: how is the old booking marked "replaced", so that
  KDE Itinerary still reads it?
  1. `reservationStatus: ReservationCancelled`: KDE Itinerary shows it cancelled;
     simple, but a missed connection is not cancelled.
  2. Kept as it is, and a field only Escale reads (`escaleReplacedBy`) in its JSON-LD:
     KDE Itinerary keeps showing it as a normal booking (to check: whether KItinerary
     keeps an unknown field through its calendar round trip).
  3. On this device only (like S045b's marks): the other devices do not see it.
  Proposed: 1 for a cancelled train, 2 for a missed connection.
- 2026-12-07: validated by the maintainer ("je valide les proposed"), with the
  proposed answer: `ReservationCancelled` for a cancelled train (1), an Escale-only
  field for a missed connection (2).
- 2026-12-09: the maintainer changed the decision ("barrer la réservation et l'exclure
  des now, un peu comme le cancelled"): `ReservationCancelled` and a plain
  `escaleReplaced` flag, with no link to the new booking, for a cancelled train and a
  missed connection alike. The old booking is not deleted: its ticket and reference may
  be needed for a refund. Validated ("Oui, mets à jour la story et vas-y").
- 2026-12-09: delivered. A replaced booking counts for no clock change nor border on
  the timeline (it is not travelled). A ride's arrival on the way (a change) is written
  in the departure's time zone: right within a country, approximately across a border.
  No undo yet: the editors do not change a status.

