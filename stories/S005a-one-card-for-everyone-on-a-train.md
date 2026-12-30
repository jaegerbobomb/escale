---
id: S005a
title: "One card for everyone on a train"
epic: import
depends_on: [S005]
status: done
bdd: true
updated: "2026-12-26"
---

## User story

> **As a** traveller booking for several people, **I want** one card per train or hotel
> with everyone on it, **so that** each person's ticket does not clutter my trip.

## Technical description

- `escale_core.batches`: the reservations of one incidence are a batch — same type and
  same trip: a train's, bus's or boat's number, departure time and station; a flight's
  number and departure day; a stay's place and check-in day; an event's or a table's
  place and start. A booking without these is a batch of its own. Storage unchanged.
- The timeline shows the batch's first booking only, with a "2 travellers" chip.
- Its detail lists every traveller (with their seat when they differ).
- **Ticket** / **Show Ticket** show the travellers' tickets side by side, a swipe apart
  (S104; asked "Whose ticket?" before).

## Acceptance Criteria

### Scenario: Two travellers on one train

* **Given** a ticket for Alix and a ticket for Léa on TGV 9339 on 8 July
* **When** the trip is shown
* **Then** there is one card for that train, saying 2 travellers

### Scenario: Each traveller's ticket

* **Given** that train's card
* **When** the user chooses "Ticket"
* **Then** Escale shows Alix's ticket, Léa's a swipe away

### Scenario: Another train is another card

* **Given** a ticket for Alix on TGV 9339 and one on IC 9264 on 8 July
* **When** the trip is shown
* **Then** there are two cards

## Notes

- 2026-12-26 (todo): split from S005, validated by the maintainer.
- 2026-12-26 (done): the jump index and the clock-change lines come once per batch too.
  The detail's seat chip and booking reference are the first traveller's; the
  travellers' row gives everyone's seat.
- 2026-12-30: "Whose ticket?" gave way to S104's carousel, the travellers' tickets a swipe
  apart; the scenario "Each traveller's ticket" says so now.
