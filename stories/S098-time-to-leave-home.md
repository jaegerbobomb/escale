---
id: S098
title: "Time to leave home"
epic: live
depends_on: [S043d, S041d, S065]
status: done
bdd: true
updated: "2026-12-28"
---

## User story

> **As a** traveller, **I want** to be told when to leave home for my first train,
> **so that** I do not have to work it out from the "From home" card.

## Technical description

- **On the phone** (S041d's planned reminders, Escale running or not): with a "From
  home" way known (S043d), a reminder at its leaving time, 5 minutes ahead: "Leave home
  for your train — Metro 4 at 07:34". A tap opens the trip on the "From home" card
  (S083's tap). It replaces the train's usual "30 minutes before" reminder, which would
  come too late or while still at home. Planned again when the way is asked again.
- **In the calendar** (S065's reminder, every device of the user): Escale's own alarm
  on the first train's event moves from "30 minutes before" to the leaving time
  (`TRIGGER` = departure minus the way's length and the 10 minutes' margin), so that the
  event keeps one alarm of Escale's, not two close together. The user's own alarms are
  kept as today. Written at the next sync once the way is known, rewritten when it
  changes, back to 30 minutes with no home place, no way, or the source off; nothing
  when the reminders switch is off. Nothing about home goes in the event: only the
  alarm's time.
- With "Live trains from Transitous" off, or no home place, nothing changes.

## Acceptance Criteria

### Scenario: A reminder to leave home on the phone

* **Given** a home place, a "From home" way leaving at 07:29 for a train at 08:01, on a phone
* **When** the reminders are planned
* **Then** a reminder comes at 07:24 to leave home, and tapping it opens the trip on the "From home" card

### Scenario: An alarm to leave home in the calendar

* **Given** a home place and a "From home" way leaving at 07:34 for a train at 08:01
* **When** the trip is synced with reminders in the calendar on
* **Then** the train's event has Escale's alarm 27 minutes before its start instead of 30, and the user's own alarms are kept

## Notes

- 2026-12-28 (proposed): asked by the maintainer ("les horaires de ces cartes peuvent
  déclencher des notifications ? … un rappel sur l'événement caldav du transport tenant
  compte du temps de trajet"). A notification pinned in the bar during the journey
  (Android "ongoing") is left out: not checked that Flet's notifications offer it.
- 2026-12-28: the maintainer hesitated between the calendar and the phone only; the
  calendar alarm replaces Escale's own 30-minute one rather than adding a second, so
  other devices ring once, as today, at a better time. Its time is the one known at the
  last sync: on the phone, the reminder follows the latest way.
- 2026-12-28 (todo): validated by the maintainer ("Ok").
- 2026-12-28 (done): the time to leave home (`transfers.LeaveHome`: when, and the first
  line with its time) is kept in the device's settings by booking, written when the
  shell finds the "From home" way of the trip on screen (S043d), so that the sync, run
  apart from the screen, reads it too. When it changes, or goes (no way, the source
  off), only that train's event goes back in the outbox (`ReservationStore.resend`);
  without a home place every kept time goes, and their events with them. The phone's
  reminder takes the place of the "30 minutes before" one; the calendar's alarm moves
  to the time to leave, the phone's comes 5 minutes earlier. A tap opens the trip at
  its top, where the "From home" card is. No screen changes.
