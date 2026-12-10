---
id: S041d
title: "Departure reminders on the phone, Escale closed"
epic: live
depends_on: [S041c]
status: done
bdd: true
updated: "2026-12-10"
released_in: 0.91.0
adr: [15]
---

## User story

> **As a** traveller with Escale on my phone, **I want** a notification before each
> departure, even with Escale closed, **so that** I leave on time without opening the
> app.

## Technical description

- Escale plans notifications on the phone for the coming departures (the next 7 days):
  a flight 3 hours before it leaves, and at its boarding time when known; a train, a
  bus or a ferry 30 minutes before. Each says what, when and from where: "TGV 6613
  leaves at 10:12", then "From Paris Gare de Lyon, platform 7".
- Android shows them at their time whether Escale runs or not, and after a restart:
  `flutter_local_notifications`'s scheduled notifications in the `escale-notify`
  extension (S041c), with its two receivers and `RECEIVE_BOOT_COMPLETED` declared
  through `[tool.flet.android.receiver]` and `permission`. Inexact alarms
  (`inexactAllowWhileIdle`): no extra permission, a few minutes late at worst when the
  phone sleeps deeply.
- They are planned again after anything that moves a departure: an import, an edit, a
  sync, a live refresh (a delay known then moves the reminder). A cancelled or replaced
  booking has none.
- The core computes the reminders (a pure function of the bookings and the time); the
  phone's adapter plans them, behind a port next to `Notifier` (ADR-0015).
- A preference, "Departure reminders", on by default; the notification permission is
  asked as in S041c.
- Not here: a delay found with Escale closed (that needs something awake: S041b, low
  priority); Linux (the calendar's reminders, S065, do it when the calendar is synced).

## Acceptance Criteria

### Scenario: A train, Escale closed

* **Given** a train at 10:12 from Paris Gare de Lyon, Escale opened once and closed
* **When** it is 09:42
* **Then** the phone shows "TGV 6613 leaves at 10:12" from Paris Gare de Lyon

### Scenario: Moved by an edit

* **Given** a reminder planned for a flight at 07:15
* **When** the user moves the flight to 09:15
* **Then** the reminder is planned for 06:15, and none remains at 04:15

## Notes

- 2026-12-10 (proposed): from the maintainer's wish for "des notifs de l'application
  quand un vol est proche", lighter than S041b's watcher.
- 2026-12-10: validated by the maintainer ("oui fais ça").
- Not checked: the reminders on a real phone after a restart, and how late an inexact
  alarm comes; checked on the CI's APK.
- 2026-12-10: delivered. The core's `reminders()` and the `ReminderPlanner` port; the
  phone's adapter (`PhoneReminders`) sends the list to `escale-notify`'s new `plan`
  method, which cancels the pending reminders and schedules the new ones
  (`zonedSchedule`, UTC, `inexactAllowWhileIdle`). The same list is not sent twice, and
  an empty one only to clear reminders planned before: a phone with nothing to remind
  is not asked for the permission. A replaced booking is cancelled (S042b): no reminder.
- The receivers and `RECEIVE_BOOT_COMPLETED` are declared in `packaging/android`; CI
  checks they are in the APK's manifest.
- Screens: one switch in Preferences, on a phone only (view `preferences-phone`).

