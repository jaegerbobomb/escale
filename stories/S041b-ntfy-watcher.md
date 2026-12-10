---
id: S041b
title: "Notify changes through ntfy, Escale closed"
epic: live
depends_on: [S041a]
status: proposed
estimate: M
bdd: true
updated: "2026-12-10"
adr: [15, 16]
---

## User story

> **As a** traveller who keeps Escale closed, **I want** my phone to be told of a
> delay, a gate or a cancellation without Google, **so that** I learn it in time.

## Technical description

- `escale-watch` (ADR-0016): a command on the user's own server, for that user, built on
  `escale-core`, shipped as a container image and an example systemd unit. It reads the
  trips from the user's Nextcloud calendar into its own store, watches the trains and
  buses from 3 hours before departure to 30 minutes after arrival, every 5 minutes, and
  tells each change worth it (S041a's rules) to the user's ntfy topic.
- `NtfyNotifier`: the core's `Notifier` (ADR-0015) for ntfy: `POST` to the topic with
  `Title`, `Priority`, `Tags`, and a bearer token if set. What was told is kept in the
  watcher's data folder: a restart tells nothing twice.
- Configuration: a TOML file (Nextcloud server, user, calendar; ntfy server, topic); the
  Nextcloud app password and the ntfy token from the environment or files, never in it.
- The ntfy Android app from F-Droid delivers without Firebase. Boarding passes are S082
  (they need `kitinerary-extractor` in the watcher, after S057).

## Acceptance Criteria

### Scenario: A delay, the app closed

* **Given** the watcher running for the user's trips and Escale closed on the phone
* **When** Transitous reports the next train 20 minutes late
* **Then** the user's ntfy topic receives "IC 9014 · Paris Gare du Nord → London St
  Pancras" with "20 min late: leaves at 08:21"

### Scenario: Told once

* **Given** the watcher told a train 20 minutes late, then restarted
* **When** Transitous still reports it 20 minutes late
* **Then** nothing more is sent to the topic

## Notes

- Split from S041 on 2026-12-03 (investigation #115), from the maintainer's wish to
  use ntfy rather than Google. To validate.
- 2026-12-06: validated by the maintainer ("les stories en attente").
- 2026-12-10: re-read before coding (proposed): ADR-0016 drafted as the story asks;
  boarding passes left for later (the extractor in the watcher); estimate L → M.
- 2026-12-10: the maintainer finds it heavy ("je pensais juste à des notifs de
  l'application quand un vol est proche"): the reminders before a departure, with
  Escale closed, are S041d, on the phone alone. This story stays for live changes with
  Escale closed, which need something awake: low priority.
