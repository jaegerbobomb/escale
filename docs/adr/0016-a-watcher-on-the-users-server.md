# ADR-0016 — A watcher on the user's own server, telling changes through ntfy

- **Status**: proposed (2026-12-10)
- **Date**: 2026-12-10
- **Deciders**: project maintainer (S041b asks for this ADR before its code)
- **Related stories**: S041b, S041d, S082; ADR-0002, ADR-0004, ADR-0005, ADR-0015

## Context

S041a and S041c tell changes while Escale runs. With Escale closed, a phone learns
nothing, and Escale will not use Google's push service (Firebase). The maintainer
chose ntfy (investigation #115): its Android app on F-Droid delivers without Firebase,
from ntfy.sh or the user's own ntfy server.

Something must then watch the trains while the phone sleeps: a part that runs on a
machine the user controls. It is Escale's first deployable part besides the apps.

Transitous's usage policy (https://transitous.org/api/, read on 2026-12-10): open
source, non-commercial, light on resources; a User-Agent naming the app, its version
and a contact; "many requests (> 720 requests / 24h) of type /plan …, many users and
automated requests are the primary source of high resource usage": such uses are to be
coordinated with Transitous on their Matrix channel.

## Decision

- **`escale-watch`**: a third workspace package, built on `escale-core` only (no Flet).
  A command that runs until stopped, shipped as a container image (Containerfile in
  `packaging/watch/`) and an example systemd unit. It runs on the user's server, for
  that user only.
- **What it reads**: the user's trips from their Nextcloud calendar (ADR-0004), with the
  same sync code as the app, into its own SQLite store in its data folder.
- **What it watches**: trains and buses only (Transitous, S040a), from 3 hours before
  departure to 30 minutes after arrival, **every 5 minutes** (the app asks every 2
  while open). A day with four trains is about 4 × 3.5 h × 12 ≈ 170 `stoptimes`/`trip`
  requests, none of type `/plan`. Boarding passes are S082 (they need the extractor).
- **What it tells**: `notifications.live_news` (ADR-0015), through a new core adapter,
  `NtfyNotifier`, the same `Notifier` port: `POST` to the topic, with `Title`,
  `Priority` and `Tags`, and a bearer token when the server needs one. What was told is
  kept in the data folder, so that a restart does not tell it again.
- **Configuration**: a TOML file (Nextcloud server, user, calendar; ntfy server and
  topic) and the two secrets from the environment or files (systemd credentials,
  container secrets): the Nextcloud app password and the ntfy token. Never in the TOML.
- **Before a public release**, the maintainer tells Transitous on Matrix: automated
  requests from self-hosted watchers.

## Consequences

- One more thing to deploy and keep running, for users who want it; the apps do not
  need it.
- The watcher and the app may both ask while the app is open: about twice the requests
  for that hour. Not coordinated in this first version.
- On ntfy.sh, anyone who guesses the topic reads the messages (train numbers, stations,
  times): the documentation recommends a long random topic, or the user's own server
  with a token.
- The topic and token stay on the user's server; Escale's apps do not know them.
