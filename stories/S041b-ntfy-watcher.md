---
id: S041b
title: "Notify changes through ntfy, Escale closed"
epic: live
depends_on: [S041a]
status: todo
estimate: L
bdd: true
updated: "2026-12-06"
---

## User story

> **As a** traveller who keeps Escale closed, **I want** my phone to be told of a
> delay, a gate or a cancellation without Google, **so that** I learn it in time.

## Technical description

- A small service the user runs on their own server (a container or a systemd unit),
  built on `escale-core`: it reads the trips from the user's Nextcloud calendar,
  watches the trains (Transitous, S040a) and the boarding passes (S045) around each
  journey, and publishes each change to the user's ntfy topic (`POST` with `Title`,
  `Priority`), on their own ntfy server or ntfy.sh.
- The ntfy Android app from F-Droid delivers without Firebase.
- An ADR first: a deployable part, its configuration (Nextcloud app password, ntfy
  topic and token), and how often it may ask Transitous (their usage policy).

## Acceptance Criteria

### Scenario: A delay, the app closed

* **Given** the watcher running for the user's trips and Escale closed on the phone
* **When** Transitous reports the next train 20 minutes late
* **Then** the user's ntfy topic receives "IC 9014: 20 min late, leaves 08:21"

## Notes

- Split from S041 on 2026-12-03 (investigation #115), from the maintainer's wish to
  use ntfy rather than Google. To validate.
- 2026-12-06: validated by the maintainer ("les stories en attente").
