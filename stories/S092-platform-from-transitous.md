---
id: S092
title: "Keep the platform Transitous gives"
epic: live
depends_on: [S040b, S041a]
status: done
bdd: true
updated: "2026-12-24"
---

## User story

> **As a** traveller, **I want** the platform Transitous knows to be in my booking, and
> to be told when it appears or changes, **so that** I go to the right platform without
> watching the screen.

## Technical description

- When Transitous gives a train's or bus's departure or arrival platform (its `track`),
  the booking keeps it: `departurePlatform` / `arrivalPlatform` are written with it when
  the booking has none or has another one. The detail shows it as any booked platform;
  the calendar event gets it at the next sync.
- A notification (S041a, S041c) tells it: "Leaves from platform 4" when a departure
  platform appears where there was none; "Platform now 7" when it changes, as today. The
  arrival platform is kept but not notified.
- The card's "platform changed" chip (S040b) still shows the change until the booking is
  written, then shows the platform as booked.
- Nothing is written while live trains are off.

## Acceptance Criteria

### Scenario: The platform appears

* **Given** a followed train whose booking has no platform
* **When** Transitous gives platform 4 for its departure
* **Then** the booking leaves from platform 4, and a notification says "Leaves from platform 4"

### Scenario: The platform changes

* **Given** a followed train booked from platform 4
* **When** Transitous gives platform 7
* **Then** the booking leaves from platform 7, and a notification says "Platform now 7"

## Notes

- 2026-12-24 (todo): asked by the maintainer ("transitous connait la plateforme de départ
  mais ne la remplit pas chez nous, il faudrait le faire et notifier l'utilisateur quand
  elle change ou apparaît"); the request is taken as its validation. Today the live
  platform is shown on the card only (S040b), and only a change from a known platform is
  notified (S041a): one that appears is not.
