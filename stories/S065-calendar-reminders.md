---
id: S065
title: "Reminders in the calendar events"
epic: sync
depends_on: [S007, S008a]
status: done
bdd: true
updated: "2026-11-29"
released_in: "0.41.0"
---

## User story

> **As a** traveller, **I want** my calendar to remind me before a departure or an
> event, **so that** I am warned on every device without Escale running in the
> background.

## Technical description

- Each event Escale writes (S007) gets a `VALARM` (`ACTION:DISPLAY`, relative
  `TRIGGER`):
  - a train, flight, bus or ferry: 30 minutes before the departure;
  - an event or a restaurant table: 1 hour before it starts;
  - a stay: none (a check-in is not a deadline).
- Escale marks its alarms (`X-ESCALE-ALARM:1`) and only ever replaces those: an alarm
  the user added in a calendar app is kept as it is, and is not doubled.
- Preference "Reminders in the calendar", on by default; changing it writes every event
  again at the next sync: off, Escale's alarms are removed; on, they are added.
- The calendar app shows the notification: tapping it opens the calendar's event, not
  Escale (a link back to Escale is investigation #60).
- Changes in real time (delay, platform, cancellation) are not reminders: S041.

## Acceptance Criteria

### Scenario: A train gets a reminder

* **Given** a train leaving at 08:01
* **When** it is written to the calendar
* **Then** the event has a display alarm 30 minutes before the start

### Scenario: The user's own alarm is kept

* **Given** an event with an alarm the user added in their calendar app
* **When** Escale writes the event again
* **Then** the user's alarm is still there, and Escale's is there once

### Scenario: Reminders turned off

* **Given** the preference "Reminders in the calendar" is off
* **When** a train is written to the calendar
* **Then** the event has no alarm from Escale

## Notes

- Proposed 2026-11-28 in answer to the maintainer's question (notifications through the
  calendar instead of Escale's own); the maintainer agreed to "follow the
  recommendations" — a story for calendar reminders, an investigation for links back to
  Escale, S041 kept for real-time changes. Status `todo` on that answer.
- Open: the offsets (30 min, 1 h) and "on by default" are proposals; KDE Itinerary's own
  choice was not checked.
- Delivered in 0.39.0. The alarms are written by `ical_mapping.to_event`; before
  sending an event again, the sync reads it on the server (one more GET) and keeps the
  alarms without `X-ESCALE-ALARM`. Changing the preference applies to the events
  written from then on: Escale has no "send every event again" yet (neither store can
  queue them all), so events already in the calendar keep what they have until they
  change. Turning reminders off therefore does not remove the existing ones; to do
  later if wanted.
- 0.41.0, asked by the maintainer after the night recap: changing the preference puts
  every event back in the outbox (`ReservationStore.resend_all`, both stores) and syncs,
  so that existing events lose or gain Escale's reminder; the limit noted for 0.39.0 is
  gone.
