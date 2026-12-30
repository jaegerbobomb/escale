---
id: S104
title: "Swipe between tickets"
epic: timeline
depends_on: [S015, S005a]
status: done
bdd: true
updated: "2026-12-29"
---

## User story

> **As a** traveller with several people's tickets for one train, **I want** to swipe
> from one ticket to the next on the full-screen ticket, **so that** I can show them one
> after the other at the gate without going back each time.

## Technical description

- The full-screen ticket (S015) of a booking with several travellers' tickets (S005a)
  becomes a carousel: a swipe left or right, or the arrows on a computer, goes to the
  next or previous traveller's ticket; dots under it and the traveller's name say which
  one is shown ("2 of 3 · Alex Martin").
- "Ticket" on such a card opens the carousel straight away, on the first traveller's
  ticket, instead of asking "Which ticket?" first.
- The screen's brightness stays up (S015) while swiping; a booking with one ticket shows
  no dots.

## Acceptance Criteria

### Scenario: Swipe to the next traveller's ticket

* **Given** a train with Jane Doe's and Alex Martin's tickets
* **When** the user opens "Ticket" and swipes left
* **Then** Alex Martin's ticket is shown, with "2 of 2 · Alex Martin"

### Scenario: One ticket, no carousel

* **Given** a train with one ticket
* **When** the user opens "Ticket"
* **Then** the ticket is shown without dots

## Notes

- 2026-12-29 (proposed): asked by the maintainer ("multi ticket c'est cool, ajouter un
  swipe / carousel sur l'écran d'affichage du ticket"). Not checked yet that Flet 1.2
  offers a page view with swipes: else a horizontal `GestureDetector` on the ticket.
- 2026-12-29 (todo): validated by the maintainer: within one booking, between its
  travellers only, not on to the return.
- 2026-12-30 (done): Flet 1.2 has a `PageView` (swipes, `next_page`, `previous_page`,
  `on_change`): `ticket_view.ticket_carousel` puts each traveller's `ticket_view` in one,
  "2 of 2 · Alex Martin" above it and the dots under it, with arrows on a computer
  (none on a phone, where one swipes). `Shell.tickets` holds the batch's tickets with
  one, `Shell.ticket` the one shown; "Whose ticket?" (S005a) is gone, its scenario says
  so now. "Ticket" opens on the booking's own ticket (the card's is the batch's first),
  so a notification's ticket opens on its traveller's. Demo views `batch-ticket` and
  `batch-ticket-next`. The swipe itself is Flutter's: the tests change the page as
  Flutter reports it, not with a gesture.
