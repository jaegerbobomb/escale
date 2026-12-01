---
id: S072
title: "A stay's check-in and check-out in the timeline"
epic: timeline
depends_on: [S010c, S031b]
status: done
bdd: true
updated: "2026-12-01"
released_in: "0.62.0"
---

## User story

> **As a** traveller staying several nights at a hotel, **I want** the timeline to show
> my check-in and my check-out at their own times, **so that** "NEXT" points at what
> comes next during the stay rather than at the hotel I am already in.

## Technical description

- A stay with both times is two timeline elements, as a rental car is (S031b): its card
  at check-in, with everything it shows today, and a short **Check-out** element at
  check-out, "Check-out · Hotel du Nord", with the time and the address.
- **NEXT** is the first element still to come: the check-in until it is past, then the
  bookings during the stay in their order, then the check-out. An ongoing stay is never
  "NEXT · now" for the whole week anymore. The band says "check-in in 3 h" and
  "check-out in 2 h", not "starts".
- The stay's card stays detailed until the check-out (the address and the contact are
  needed during the stay), then folds into a one-line row as other past bookings do;
  the check-out element folds once its time is past.
- A stay with only one of its times stays one element, as today.
- Jumping to the stay (S011) goes to its card, not to the check-out; the weather (S051)
  sits on the card.

## Acceptance Criteria

### Scenario: During the stay

* **Given** a stay from 10 to 17 December and a museum visit on 12 December
* **When** it is 12 December at 9:00
* **Then** the museum visit is next
* **And** the timeline shows the stay, the museum visit, then the check-out

### Scenario: The day of arrival

* **Given** a stay from 10 to 17 December and a museum visit on 12 December
* **When** it is 10 December at 10:00
* **Then** the stay is next and its band says "check-in in 5 h 00"

### Scenario: The last morning

* **Given** a stay from 10 to 17 December and a museum visit on 12 December
* **When** it is 17 December at 9:00
* **Then** the check-out is next and its band says "check-out in 2 h 00"

## Notes

- 2026-12-01: asked by the maintainer ("si j'ai une réservation d'un hôtel sur plusieurs
  jours, les évènements qui ont lieu durant le séjour sont affichés à côté et 'next ·
  now' est toujours sur l'hôtel, c'est un peu contre-intuitif"), validated ("Oui vas-y,
  écris la story et code-la").
- 2026-12-01, delivered in 0.62.0: in `escale_flet.timeline`, `elements` gives a stay
  with both times as `(r, None)` and `(r, "checkout")`; `_due` makes the stay due at its
  check-in only, for NEXT (`trip_view`, `next_segment`); `_checkout_body` draws the
  check-out; the band says "check-in in" / "check-out in". S010b's and S011's tests
  count the check-out element now. The demo's `/trip-stay` is the London trip on its
  second morning.
