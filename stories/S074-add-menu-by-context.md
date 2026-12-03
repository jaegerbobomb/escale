---
id: S074
title: "Add menu by context, New trip"
epic: browse
depends_on: [S033, S067, S019]
status: done
bdd: true
updated: "2026-12-03"
released_in: "0.74.0"
---

## User story

> **As a** traveller, **I want** the "Add" menu to offer what fits the page I am on, and
> to create a trip before I have any ticket, **so that** I add a booking where I mean to
> without reading a list of six entries.

## Technical description

- KDE Itinerary asks for a trip before a booking is added by hand. Escale does not:
  a booking added outside any trip still finds its trip by the grouping rules (S010a,
  S068), or makes one. What changes is the menu, which depends on the page:

  | Where | "Add" menu |
  |---|---|
  | A trip on screen (Current, or a trip opened from My trips) | Import a file…, Scan or paste…, Add a booking… |
  | Current, no trip | Import a file…, Scan or paste…, New trip…, Add a booking… |
  | My trips (the list), Statistics | Import a file…, New trip…, New outing… |

- "Add manually…" is renamed **"Add a booking…"**, and the import sheet's "Add manually"
  button (S004, S018) "Add a booking". "Search a train…", disabled since S002, is gone
  until S044 brings it.
- "Add a booking…" from a trip keeps S067: the editor starts on that trip's dates.
- **New trip…** asks for a name, a first day and a last day (the last on or after the
  first). It makes a **planned trip**, as S033 makes a planned outing: one event booking
  with the trip's name, from the first day at 00:00 to the last at 23:59 (local time),
  marked pending (`ReservationPending`), and the trip gets that name as the user's own
  (S036a). The bookings of those days join it by the grouping rules, since they start
  before it ends. No new storage or sync format; KDE Itinerary shows it as an event over
  those days.
- After Create, My trips opens on the new trip, with a toast.
- In the timeline, a planned event over several days says its days ("Mon 7 Dec to Sat 12
  Dec · planned"), not "planned, all day", with a suitcase icon, not an event's ticket.
  Its card shows only while the trip holds nothing else: once a booking joins, the
  timeline, "Jump to" and the My trips card show the bookings only. In My trips, an
  empty planned trip's card has the suitcase and says "Planned".
- Dates that overlap an existing trip make the planned trip join it, as any booking
  would: the existing trip takes the new name. Said in the how-to, not prevented.

## Acceptance Criteria

### Scenario: The menu in a trip

* **Given** the trip "London" is on the Current page
* **When** the user opens the "Add" menu
* **Then** it offers "Import a file…", "Scan or paste…" and "Add a booking…"

### Scenario: The menu on Current with no trip

* **Given** no trip is current or upcoming
* **When** the user opens the "Add" menu on the Current page
* **Then** it offers "Import a file…", "Scan or paste…", "New trip…" and "Add a booking…"

### Scenario: The menu in My trips

* **Given** the My trips page shows the list of trips
* **When** the user opens the "Add" menu
* **Then** it offers "Import a file…", "New trip…" and "New outing…"

### Scenario: New trip

* **Given** no trip between 7 and 12 December
* **When** the user creates the trip "Scotland" from 7 to 12 December
* **Then** My trips shows the trip "Scotland" from 7 to 12 December

### Scenario: A booking joins the new trip

* **Given** the planned trip "Scotland" from 7 to 12 December
* **When** a stay in Edinburgh from 8 to 10 December is added
* **Then** the stay is in the trip "Scotland"

### Scenario: The planned trip's card goes once a booking joins

* **Given** the planned trip "Scotland" from 7 to 12 December
* **When** a stay in Edinburgh from 8 to 10 December is added
* **Then** the trip's timeline shows the stay and no planned card

### Scenario: The last day before the first

* **Given** the "New trip" window
* **When** the user sets the first day to 12 December and the last to 7 December
* **Then** "Create" is disabled and the window says the last day comes after the first

## Notes

- 2026-12-03: the maintainer, on KDE Itinerary's "create a trip first": "est-ce qu'on fait
  pareil, et on ne met le create que si on est déjà dans un trip ? … je sais pas si c'est
  très ergonomique". Proposed instead: keep the grouping, make the menu depend on the
  page, rename "Add manually…". Accepted ("oui écris la story, todo et code-la"), so the
  story starts in `todo`.
- Statistics is not in the accepted table; it gets My trips' menu (no trip on screen,
  nothing to add a booking to).
- 2026-12-03, delivered in 0.74.0:
  - `escale_core.outings`: `new_trip` and `create_trip`, the planned outing's event over
    several days;
  - `shell.ADD_MENUS` by page; both "Add" menus are rebuilt with each view; a trip
    opened from My trips shows "Add" after "‹ My trips" (it had no "Add" before);
  - `outing_dialog.trip_dialog`: name, first and last day, the editors' date pickers, a
    bottom sheet on a phone, following the window across 450 px;
  - the timeline says "Mon 7 Dec to Sat 12 Dec · planned" for a planned trip;
  - demo views `new-trip`, `trip-planned`, `add-menu-trip`, `add-menu-trips`,
    `add-menu-opened`; how-to `docs/how-to/plan-a-trip.md`, the menu table in
    `docs/reference/window-layout.md`.
- 2026-12-03, after the first screenshots, the maintainer: "cache la carte du trip prévu
  dès qu'il y a une résa, et quand il n'y a rien mets lui plutôt l'icone valise ou
  island". Flet has no island icon (only `BEACH_ACCESS`, a parasol): the suitcase
  (`LUGGAGE_OUTLINED`) it is. `escale_core.outings.bookings` and `is_planned_trip`;
  a planned outing (S033) keeps its card, as before.
