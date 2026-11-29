---
id: S065
title: "Reminders in the calendar events"
epic: sync
depends_on: [S007, S008a]
status: todo
estimate: S
bdd: true
updated: "2026-11-29"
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
- Preference "Reminders in the calendar", on by default; off, Escale removes its own
  alarms at the next sync and writes no new ones.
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
