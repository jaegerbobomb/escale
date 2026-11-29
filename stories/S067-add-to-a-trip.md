---
id: S067
title: "Add a booking from a trip"
epic: browse
depends_on: [S018, S010a]
status: todo
estimate: S
bdd: true
updated: "2026-11-29"
---

## User story

> **As a** traveller, **I want** to add a booking from the trip I am looking at, **so
> that** it lands in that trip without typing its dates from scratch.

## Technical description

- Trips are made by dates (S010a): a booking joins a trip when it falls inside it or
  within a day of its ends. There is no list of members to add to.
- "Add manually…" opened from a trip's view pre-fills the editor's start date with the
  trip's first day (or today, when today is inside the trip); the user changes it as
  needed. From the empty state, nothing is pre-filled (as now).
- If the saved booking falls outside the trip, it goes where its dates put it, and the
  app says which trip it joined (a toast), so that it is not "lost".

## Acceptance Criteria

### Scenario: Add a train from a trip

* **Given** the trip "Lyon" from 3 to 9 July
* **When** the user adds a train from that trip
* **Then** the train editor's date is 3 July

### Scenario: A booking outside the trip

* **Given** the trip "Lyon" from 3 to 9 July
* **When** the user adds from it a train on 20 July
* **Then** the app says the train is in another trip

## Notes

- Asked by the maintainer on 2026-11-29 after trying the first APK ("on ne peut pas
  ajouter un trajet à un trip existant"); validated the same day (`todo`).
- Renaming a trip is S036 (validated the same day).
