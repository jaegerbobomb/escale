---
id: S083
title: "The ticket in a notification"
epic: live
depends_on: [S041d, S015]
status: done
bdd: true
updated: "2026-12-10"
released_in: 0.92.0
adr: [15]
---

## User story

> **As a** traveller on a trip or an outing, **I want** a notification that opens my
> ticket at once while it is about to be needed, **so that** I show it at the gate
> without looking for it in Escale.

## Technical description

- On an Android phone, for each booking with a ticket (S015: a barcode, or the kept
  document of a transport or an event), a lasting notification from shortly before it
  starts until it ends: 30 minutes before a train, a bus or a ferry, 3 hours before a
  flight, an hour before an event or a museum visit; until the arrival, or the event's
  end (else 3 hours after its start). "TGV 6613 · Coach 12, seat 41", with **Show
  Ticket**.
- Tapping it, or **Show Ticket**, opens Escale on that ticket (S015's ticket view),
  Escale running or not. The barcode is never in the notification: the phone shows it
  only once unlocked and in Escale.
- Planned ahead like S041d's reminders, Escale closed or not: Android shows it at its
  time and removes it at the end (`timeoutAfter`); the user can swipe it away. Planned
  again after an import, an edit, a sync, a live refresh (a delay moves it).
- Tapping S041d's reminders opens the booking's ticket too, when it has one, else its
  detail.
- `escale-notify` (S041c) answers a tap with an event to Python carrying the booking's
  reference; the shell opens its ticket, or says the booking is gone.
- Preferences, on a phone: "The ticket in a notification during a trip", on by default.
- Not here: Linux (the desktop has no lock screen use for it); the ticket's barcode in
  the notification or on the lock screen.

## Acceptance Criteria

### Scenario: The ticket at hand

* **Given** a train at 10:12 with a ticket barcode, Escale closed
* **When** it is 09:42
* **Then** the phone shows "TGV 6613" with "Show Ticket" until the train arrives

### Scenario: Straight to the ticket

* **Given** that notification
* **When** the user taps "Show Ticket"
* **Then** Escale opens on the train's ticket

### Scenario: An outing

* **Given** a museum visit at 15:00 with its ticket
* **When** it is 14:00
* **Then** the phone shows the visit with "Show Ticket"

## Notes

- 2026-12-10 (proposed): from the maintainer ("une notification avec l'accès direct
  au billet en cours si un outing ou un trip est en cours ou prévu pour très bientôt").
- 2026-12-10: validated by the maintainer ("je valide S083").
- To check while building: what flutter_local_notifications 22.3.3 gives on a tap that
  launched the app (`getNotificationAppLaunchDetails`) and on one while it runs
  (`onDidReceiveNotificationResponse`), through a Flet extension.
- 2026-12-10: delivered. `escale_core.ticket_notices` (a pure function, as S041d's
  reminders); the phone's planner sends them with the reminders to `escale-notify`,
  which schedules each as an ongoing notification with a "Show Ticket" action and
  `timeoutAfter`, under an id taken from its booking (a CRC32 of its key), so that one
  planned again while shown replaces it rather than doubling it; notices no longer
  wanted are cancelled. The Dart side initialises the plugin when the service starts,
  hears taps (`onDidReceiveNotificationResponse`) and the tap that launched Escale
  (`getNotificationAppLaunchDetails`), and sends an `opened` event with the booking's
  key; the shell opens its ticket, else its detail, after the first refresh when Escale
  is starting, and says when the booking is gone.
- Checked against flutter_local_notifications 22.3.3's sources: `initialize`,
  `getNotificationAppLaunchDetails`, `getActiveNotifications`, `AndroidNotificationAction`,
  `ongoing`, `autoCancel`, `onlyAlertOnce`, `timeoutAfter`. Not checked on a phone.

