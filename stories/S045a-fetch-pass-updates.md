---
id: S045a
title: "Fetch newer versions of updatable passes"
epic: live
depends_on: [S038, S039, S076a]
status: done
bdd: true
updated: "2026-12-07"
released_in: "0.80.0"
---

## User story

> **As a** traveller with a boarding pass, **I want** Escale to fetch the newer version
> of my pass when the issuer allows it, **so that** gate, seat and times stay right.

## Technical description

- A pass is updatable when its `pass.json` has `webServiceURL` and
  `authenticationToken` (`pkpass.updatable`, S076a).
- Request: `GET <webServiceURL>/v1/passes/<passTypeIdentifier>/<serialNumber>` with
  `Authorization: ApplePass <authenticationToken>` and `If-Modified-Since` (the time
  of the stored version). `304`: unchanged. `200`: a whole new `.pkpass`, imported as
  S076a imports a newer version (the file replaced, the booking merged).
- When: on "Refresh" (S038), and while the trip is current, at most every 15 minutes.
  Only if the "Pass updates" source is on (a new entry in S039's list, off by default):
  the request tells the issuer that this pass is still in use.
- The updated booking syncs (S007), so the calendar event and the other devices show
  the new values.
- Errors (`401`, unreachable, not a pass): the booking keeps its last version and the
  tracking indicator (S038) says why.

## Acceptance Criteria

### Scenario: Nothing changed

* **Given** an updatable boarding pass and pass updates on
* **When** the issuer answers that the pass is not modified
* **Then** the booking is unchanged

### Scenario: Pass updates turned off

* **Given** the "Pass updates" source is off
* **When** the user refreshes
* **Then** no request is made to the issuer

### Scenario: The change reaches the calendar

* **Given** an updatable boarding pass on a synced account, and pass updates on
* **When** the issuer serves a new version with a new departure time
* **Then** the booking's calendar event has the new departure time after the next sync

## Notes

- Split from S045 on 2026-12-05 (proposed): fetching (core, source, refresh) and
  showing the changes (UI) are each about a day.
- 2026-12-06: split validated by the maintainer ("je valide [...] le split").
- 2026-12-07, delivered in 0.80.0: `escale_core.pass_updates` (`request`, `PassUpdates`),
  `http.get_file`, the "Pass updates" source (no fixed host: the issuer's, named in the
  pass; only HTTPS is asked, as the token goes with the request). `If-Modified-Since`
  is the time the stored version was kept (its file's time). Asked on "Refresh" for
  the trip on screen, and every 15 minutes for the current trip while the app runs,
  only for bookings not over. On a phone nothing is asked: the pass is read again
  by KItinerary, on Linux (ADR-0003), and the updated booking arrives through the
  sync. Why the last ask failed is kept while the app runs, not saved. The flight's
  "Live data" row says "Pass updates: newer versions come from the issuer", or "Pass
  not updated: …". Demo view `flight-pass-updates`; how-to
  `keep-a-boarding-pass-up-to-date.md`; reference `online-services.md`.
