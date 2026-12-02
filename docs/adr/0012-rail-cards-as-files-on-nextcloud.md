# ADR-0012 — Rail cards as files on Nextcloud, not calendar events

- **Status**: accepted (2026-12-02)
- **Date**: 2026-12-01
- **Deciders**: project maintainer (chose "on the device + Nextcloud"; this records how,
  written during a delegated night and accepted the next morning)
- **Related stories**: S055a, S055b; ADR-0004

## Context

S055a keeps rail cards and other program memberships (schema.org `ProgramMembership`)
on the device. The maintainer wants them on every device too. ADR-0004 makes the
user's Nextcloud the source of truth. There, reservations are calendar events and
documents are files under `Escale/`. A card has no date to be an event on, and unlike
a document it changes: a renewal keeps the card and moves its end date.

KDE Itinerary keeps each card as a JSON file of its own and exports it as
`custom/org.kde.itinerary/programs/<id>` in an `.itinerary` file. It has no Nextcloud
sync of its own for cards (not verified beyond its export code read for S028).

## Decision

- A card is a file `Escale/programs/<id>.json`: the card's JSON-LD as Escale keeps it on
  the device, under the id KDE Itinerary gave it, or a new UUID.
- A sync run (after the documents, before the events) compares the device's cards, the
  server's, and a fingerprint per id of what both held after the last run, kept on the
  device (`programs-synced.json`). This tells a card added on one side from one removed
  on the other, and a change from no change.
- When both sides changed the same card, the server's version wins, as for events
  (ADR-0004). A file in the folder that is not a card is left alone.
- The adapter gains three WebDAV calls: list a folder's files (`PROPFIND`, depth 1),
  write a file over the one there (`PUT` without `If-None-Match`, unlike documents),
  and delete a file.

## Consequences

**Positive**
- The cards follow the user, offline first, with no new service: the same account.
- A file per card, in KDE Itinerary's JSON, can be read by hand or by another app.

**Costs / risks**
- No change history and no merge: the last writer to reach the server wins a conflict.
- The same card imported separately on two devices gets two ids and shows twice until
  one is removed (the device merges on import by program and number, not on sync).
- Health certificates and wallet passes (S055c) will need their own folder.

## Rejected alternatives

- **Calendar events** (an all-day event at the card's end date): a card is not an
  event, and the user's calendar would show one per card.
- **One file for all the cards**: a conflict on one card would hold back the others,
  and each run would rewrite the whole file.
