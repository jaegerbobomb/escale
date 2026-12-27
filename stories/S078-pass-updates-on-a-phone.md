---
id: S078
title: "Pass updates on a phone"
epic: live
depends_on: [S045a, S045b, S009b]
status: done
bdd: true
updated: "2026-12-07"
adr: [3]
---

## User story

> **As a** traveller at the airport with only my phone, **I want** Escale on the phone
> to fetch the newer version of my boarding pass and show what changed, **so that**
> I see the new gate and the right barcode without a computer running somewhere.

## Technical description

- Today (S045a) only Linux fetches: a phone has no `kitinerary-extractor` (ADR-0003),
  so it cannot turn a new `.pkpass` into a booking. The fetch itself (`PassUpdates`,
  `http.get_file`) has no such limit.
- On a phone, with "Pass updates" on, for the current trip's updatable passes (the
  `.pkpass` is on the phone through S009b):
  - fetch as S045a does (Refresh, and every 15 minutes while the app is open);
  - on `200`, replace the stored pass file, so the barcode and the pass shown are the
    issuer's latest;
  - compare the old and new `pass.json` fields by their `key` (header, primary,
    secondary, auxiliary fields) and show the moved ones as S045b's chips, with
    **the issuer's own labels** ("GATE K32 → K40"), no extractor needed;
  - upload the new pass to Nextcloud (`Escale/passes/<type>/<serial>.pkpass`), so a
    Linux Escale re-reads it into the booking when one runs.
- The booking itself (calendar event, times) is not changed on the phone: without the
  extractor the phone cannot tell which field is the departure time.
- Layers: `escale_core.pass_updates` (a mode that keeps the file without importing),
  `pkpass` (field diff), `pass_changes` (changes from `pass.json`), `shell.py`
  (drop the phone exclusion).

## Acceptance Criteria

### Scenario: A new gate on the phone

* **Given** Escale on a phone, pass updates on, and an updatable boarding pass whose gate is K32
* **When** the issuer serves a new version whose gate field says K40
* **Then** the booking shows the chip "GATE K32 → K40"
* **And** the stored pass is the new version

### Scenario: The new pass reaches the other devices

* **Given** Escale on a phone, pass updates on and a Nextcloud account
* **When** the issuer serves a new version of a pass
* **Then** the new pass replaces the old one on the Nextcloud

### Scenario: Nothing changed

* **Given** Escale on a phone and an updatable boarding pass
* **When** the issuer answers that the pass is not modified
* **Then** the stored pass and the booking are unchanged

## Notes

- Proposed on 2026-12-07 after the maintainer asked why pass updates were off on a
  phone ("c'est probablement là que c'est le plus utile").
- To check before coding: whether a Linux Escale re-reads a pass that changed on the
  Nextcloud (S076a replaces it on import; a pass replaced on the server may not be
  noticed). If not, that is a scenario to add here.
- Fetching while the app is closed needs Android background work (S041c territory),
  out of scope.
- Rejected: building KItinerary for Android (ADR-0003's later option): heavy, a
  separate decision.
- 2026-12-07: validated by the maintainer ("je valide S078"), who wants KItinerary
  built for Android eventually rather than relying on a Linux machine somewhere
  (investigation #134). S078 stays useful then: the fetch and the pass file are the same.
- 2026-12-27 (done): a phone keeps the newer pass as sent (`PassUpdates.keeps`, set by
  the shell to "on a phone") and tells what moved from the `pass.json` front fields
  under the issuer's labels (`pass_changes.field_changes`); the stores' `renew_pass`
  writes it over the kept copy and marks it unsent, so the next sync replaces it on the
  Nextcloud (passes are written over the one there, S076a). The check asked above: a
  Linux Escale does not re-read a pass replaced on the Nextcloud (documents are fetched
  only when missing); with pass updates on, it asks the issuer itself (S045a), so it
  gets the same version. Left as is; a story if the maintainer wants Linux to notice.
