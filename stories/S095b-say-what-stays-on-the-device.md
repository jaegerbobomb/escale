---
id: S095b
title: "Say what stays on the device"
epic: sync
depends_on: [S095a]
status: todo
estimate: S
bdd: true
updated: "2026-12-26"
---

## User story

> **As a** traveller with a CalDAV calendar, **I want** Escale to say what it keeps
> only on this device, **so that** I am not surprised my tickets are not on my other
> devices.

## Technical description

- The account dialog asks for a "Nextcloud or CalDAV server"; a server that is neither
  says "No Nextcloud or CalDAV server answers at this address."
- Connected to a CalDAV server, the preferences say: "Ticket files, passes and the inbox
  stay on this device: they need a Nextcloud." No mention of the `Escale` folder.

## Acceptance Criteria

### Scenario: The preferences of a CalDAV account

* **Given** an account on a CalDAV server
* **When** the user opens the preferences
* **Then** they say ticket files stay on this device

## Notes

- 2026-12-26 (todo): split from S095, validated by the maintainer.
