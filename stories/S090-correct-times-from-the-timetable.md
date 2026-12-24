---
id: S090
title: "Offer the timetable's times instead of wrong ones"
epic: live
depends_on: [S089, S040a]
status: done
bdd: true
updated: "2026-12-24"
---

## User story

> **As a** traveller whose booking has a wrong time (a typo in a train I added, a
> timetable changed since I booked), **I want** Escale to tell me and offer the right
> one, **so that** my trip and my calendar say when the train really leaves.

## Technical description

- A train or bus with a time and a number that Transitous does not find at that time
  (S040a matches the exact booked time) is looked for by its number on its day, as S089
  does, once per run. Found at another time, or found with an **arrival** time that is
  not the booking's, its detail shows, under the journey: "The timetable says 17:34 →
  20:34" with **Use These Times**; its card a short "Timetable: 17:34" chip ("Timetable:
  arrives 20:34" when only the arrival differs).
- **Use These Times** writes the timetable's departure and arrival times into the
  booking (as S089 fills them, at each station's offset); its calendar event is written
  again at the next sync. Nothing changes until the user chooses it; **Not Now** hides
  the offer for that booking, kept on the device.
- A delay is not a wrong time: Transitous's expected times are never offered, only its
  timetable's (`scheduledDeparture`, `scheduledArrival`).
- Not in this story: a station that differs (another train with that number elsewhere).

## Acceptance Criteria

### Scenario: A wrong time

* **Given** a booking for TGV 8905 from Paris Montparnasse on 23 December at 17:30
* **When** Escale asks Transitous for live trains
* **Then** its detail offers the timetable's 17:34 → 20:34

### Scenario: Using them

* **Given** that offer
* **When** the user chooses "Use These Times"
* **Then** the booking leaves at 17:34 and arrives at 20:34

## Notes

- 2026-12-24 (proposed): from the maintainer ("un indicateur qui propose d'écraser les
  horaires indiqués s'ils sont faux"), after S089. To validate.
- 2026-12-24 (todo): validated by the maintainer. Widened to a wrong arrival time, after
  they reported that a wrong arrival showed nothing: the train was found by its
  departure, and the card showed the timetable's arrival as if it were a delay. S040a's
  "not known at that time" now means a number not on that day: a known number at
  another time is a wrong time, found.
