---
id: S045
title: "Update passes"
epic: live
depends_on: [S038, S039, S076a]
status: split
estimate: M
bdd: true
updated: "2026-12-06"
---

## User story

> **As a** traveller with a boarding pass, **I want** my pass to update itself when the
> issuer allows it, and to see on the booking what changed, **so that** gate, seat and
> times stay right and I notice when they move.

## Technical description

- A pass is updatable when its `pass.json` has `webServiceURL` and
  `authenticationToken` (S076a records it).
- Apple's protocol: the issuer's server pushes a notification to the devices registered
  for the pass, then each device asks for the latest version. Escale cannot register for
  those pushes (they go through Apple to Apple Wallet), so it asks itself:
  `GET <webServiceURL>/v1/passes/<passTypeIdentifier>/<serialNumber>` with
  `Authorization: ApplePass <authenticationToken>` and `If-Modified-Since` (the time of
  the stored version). `304`: unchanged. `200`: a whole new `.pkpass`, which replaces the
  stored one by type and serial (S076a) and goes through the extractor again.
- When: on "Refresh" (S038), and while the trip is current, at most every 15 minutes
  (to tune). Only if the "Pass updates" source is on (a new entry in S039's list, off by
  default): the request tells the issuer
  that this pass is still in use.
- **Visible on the booking**: the fields that changed (gate, seat, boarding or departure
  time, terminal) are shown old → new on the card and in the detail, with "Updated by
  <issuer> at <time>", until the user opens the detail. Unchanged fields are not marked.
- The updated booking syncs (S007), so the calendar event and the other devices show
  the new values. A notification goes out if notifications are on (S041).
- Errors (`401`, unreachable): the booking keeps its last version and the tracking
  indicator (S038) says why.

## Acceptance Criteria

### Scenario: Gate change shown on the booking

* **Given** an updatable boarding pass with gate "K32" and pass updates on
* **When** the issuer serves a new version with gate "K40"
* **Then** the flight card shows the gate "K32 → K40"
* **And** the detail says "Updated by" the issuer with the time of the update

### Scenario: Nothing changed

* **Given** an updatable boarding pass
* **When** the issuer answers that the pass is not modified
* **Then** the booking is not marked as updated

### Scenario: Pass updates turned off

* **Given** the "Pass updates" source is off
* **When** the user refreshes
* **Then** no request is made to the issuer

### Scenario: The change reaches the calendar

* **Given** an updatable boarding pass on a synced account
* **When** the issuer serves a new version with a new departure time
* **Then** the booking's calendar event has the new departure time after the next sync

## Notes

- Proposed 2026-11-25 to bring Escale close to KDE Itinerary on Android (gap review
  against apps.kde.org/itinerary and its release notes).
- 2026-12-03: the way flights' gates and boarding reach Escale (investigation #115).
  The update request (`GET <webServiceURL>/v1/passes/<type>/<serial>`,
  `Authorization: ApplePass <token>`) is to confirm on a real boarding pass: which
  airlines serve updates is not known.
- 2026-12-03: changes made visible on the booking, at the maintainer's request; the
  protocol written out (no push registration possible, polling only); depends on S076.
- 2026-12-04: validated by the maintainer ("S076 et S045 en todo").
- 2026-12-04: depends on S076a since S076's split (the pass kept by type and serial).
- 2026-12-06: over ~300 lines of production code, split into S045a (fetching newer
  versions) and S045b (the changes shown on the booking); validated by the maintainer.
