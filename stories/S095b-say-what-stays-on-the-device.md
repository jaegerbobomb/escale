---
id: S095b
title: "Say what stays on the device"
epic: sync
depends_on: [S095a]
status: done
bdd: true
updated: "2026-12-26"
---

## User story

> **As a** traveller with a CalDAV calendar, **I want** Escale to say what it keeps
> only on this device, **so that** I am not surprised my tickets are not on my other
> devices.

## Technical description

- The account's group is "Sync account", its field "Server address", its help: "Your
  trips are saved to a calendar on your server, so you find them on all your devices.
  With Nextcloud, your tickets and passes are saved too. On Nextcloud, use an app
  password (Settings › Security)." A server that is neither says "No Nextcloud or
  CalDAV calendar found at this address."
- Connected to a CalDAV server, the group is "CalDAV calendar" and says: "Only your
  trips are synced. Your tickets, passes and shared files stay on this device: syncing
  them needs Nextcloud."

## Acceptance Criteria

### Scenario: The preferences of a CalDAV account

* **Given** an account on a CalDAV server
* **When** the user opens the preferences
* **Then** they say ticket files stay on this device

## Notes

- 2026-12-26 (todo): split from S095, validated by the maintainer.
- 2026-12-26 (done): the wording was rewritten with the maintainer, who found the first
  one clumsy ("on ne comprend pas trop"): what is synced first, then what is not;
  "shared files" rather than "inbox".
