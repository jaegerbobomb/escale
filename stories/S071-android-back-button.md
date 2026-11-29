---
id: S071
title: "Android's back button goes back in the app"
epic: foundation
depends_on: [S013]
status: done
estimate: S
bdd: true
updated: "2026-11-29"
released_in: "0.43.0"
---

## User story

> **As a** traveller on Android, **I want** the back button (or gesture) to go back
> one step in Escale, **so that** it does not close the app when I leave a detail.

## Technical description

- The root view refuses the system's back (`can_pop = False`); Escale handles it in
  `on_confirm_pop` and goes back one step, in this order:
  1. a ticket shown full screen closes;
  2. a booking's detail closes (back to the timeline, at that booking);
  3. a trip opened from "My trips" closes (back to the list);
  4. another tab than "Current" goes back to "Current".
- With nothing left to go back to, the back is let through and Android closes the app,
  as before.
- Dialogs and sheets (preferences, editors, About) are routes of their own: the back
  button already closes them.

## Acceptance Criteria

### Scenario: Back from a detail

* **Given** the detail of a booking of the current trip
* **When** the user presses Android's back button
* **Then** the timeline of the trip is shown and the app stays open

### Scenario: Back from a trip opened in My trips

* **Given** a trip opened from "My trips"
* **When** the user presses Android's back button
* **Then** the list of trips is shown

### Scenario: Back from the timeline

* **Given** the timeline of the current trip
* **When** the user presses Android's back button
* **Then** the app closes

## Notes

- Asked by the maintainer on 2026-11-29 ("que le bouton retour arrière d'Android fasse
  un retour dans l'App"); written as asked, `todo` on that request.
- That `confirm_pop(True)` on the root view closes the app is Flet's documented
  behaviour of `View.on_confirm_pop`, not observed here: the device check will tell.
- Delivered in 0.43.0; the maintainer checked it on a phone ("ça marche").
