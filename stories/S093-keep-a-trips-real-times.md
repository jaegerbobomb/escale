---
id: S093
title: "Keep a train's real times"
epic: live
depends_on: [S038, S040b]
status: done
bdd: true
updated: "2026-12-26"
---

## User story

> **As a** traveller whose train was late, **I want** Escale to remember when it really
> left and arrived, **so that** the delay is still there once the train is over or the
> app was closed.

## Technical description

- The last times Transitous gave for a followed train or bus (expected departure and
  arrival, platforms) are kept on the device, next to the settings, by booking. Not in
  the booking: it stays the ticket, as KDE Itinerary keeps its live data apart from its
  reservations (`custom/org.kde.itinerary/…` in its exports, S028).
- Kept times are shown as live ones were (S040b), after a restart and live trains on or
  off; once the train is over, its folded card says how late it arrived ("50 min late").
- Once over, the detail's **Live data** row says "Arrived 13:00 · 50 min late", or
  "Arrived on time"; a cancelled train keeps "Cancelled by the operator".
- Kept on this device only: not synced, not in the calendar event, not in an
  `.itinerary` export (KDE Itinerary's live data format was not checked). Kept times of
  a deleted booking are dropped.
- Not in this story: delays in the statistics.

## Acceptance Criteria

### Scenario: A late train, once over

* **Given** a train booked to arrive at 12:10 that Transitous last expected at 13:00
* **When** Escale is opened again after it arrived
* **Then** its detail says "Arrived 13:00 · 50 min late", and its card "50 min late"

### Scenario: On time

* **Given** a train that Transitous last expected on time
* **When** Escale is opened again after it arrived
* **Then** its detail says "Arrived on time"

## Notes

- 2026-12-26 (todo): from the maintainer, after a train 50 min late left no trace once
  over ("il m'a laissé l'heure d'arrivée d'origine et je n'ai pas de trace du retard");
  written and started on their go ("Oui ouvre la story et enchaîne"). The part that was
  a bug (the train dropped before it arrived) was fixed under S038 (0.102.1).
- 2026-12-26 (maintainer: "Il faudrait arrêter de chercher quand on dépasse la date"):
  once the day a train arrived on is over, opening it asks Transitous nothing; its
  Live data row shows what was kept, else "Over: Transitous is no longer asked". A
  train known by its day only (S089) is still asked once, for its times. Tests
  `test_past_its_date_transitous_is_no_longer_asked` (red before) and
  `test_on_its_date_after_it_arrived_it_is_still_asked`.
