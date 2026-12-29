---
id: S103
title: "An outing's own page"
epic: outings
depends_on: [S032, S033, S035, S022]
status: todo
bdd: true
estimate: M
updated: "2026-12-29"
---

## User story

> **As a** user, **I want** an outing to open on a page made for one evening out,
> **so that** I see at once what, where and when, rather than a trip's timeline with two
> cards lost in a wide window.

## Technical description

Today an outing opens as a trip does: the title (often long, "Concert at the Philharmonie
+ Le Grand Café"), a small "Outing" chip, the "Go to" index and the timeline's cards
stretched over the whole width. For an outing:

- **A header made for it**: the outing's icon (the first booking's: event, restaurant…)
  large, its name (wrapped on two lines at most, then ellipsis), the day in full
  ("Saturday 18 July 2026"), the hours from the first start to the last end
  ("19:30 – 23:30"), and the state: "In 10 days", "Tonight", "Now", "Past" (a past outing
  is greyed as a past trip is in "My trips").
- **Its places**: under the header, the venue and its address, with "Directions" (the
  map app, S022) and, for an outing to come with a home place, the "From home" way
  (S043d). The tickets' button stays in the header bar.
- **Its bookings**: the cards as today, without the "Next" banner for a past outing.
- **A booking of an outing opened on its own** (an event, a restaurant): its detail
  starts with the same header, the booking's icon, its whole name (on three lines at
  most) rather than only the bar's truncated title, its day and time, and its kind
  ("Event", "Restaurant"); "Show Ticket" is under it, a pill centred as libadwaita's
  status page has its action, the whole width under 450 px, rather than alone at the
  top left. Its rows (place, travellers, reference) and actions follow as today.
- **No "Go to" index** for an outing: the content is at most 720 px wide, centred, on a
  wide window.
- A trip keeps its page as today.

## Acceptance Criteria

### Scenario: An outing to come

* **Given** the outing "Concert at the Philharmonie" in 10 days, from 19:30 to 23:30
* **When** it is opened from "My trips"
* **Then** its page shows the event's icon, the day in full, "19:30 – 23:30", "In 10 days" and the venue's address, without the "Go to" index

### Scenario: An event's detail

* **Given** the event "Christmas concert at the church of Saint-Example", with a ticket
* **When** its card is opened on a phone
* **Then** its detail shows the event's icon, its whole name, "Tuesday 15 December 2026 · 20:00" and "Event", then "Show Ticket" across the width

### Scenario: A past outing

* **Given** an outing that took place last month
* **When** it is opened from "My trips"
* **Then** its header says "Past" and no card has the "Next" banner

## Notes

- 2026-12-29 (proposed): asked by the maintainer ("quand je clique sur un outing passé …
  l'affichage est moche, la page est pas très équilibrée, pas d'indication que c'est un
  outing"). Screens to validate from screenshots at 1000, 500 and 380 px, light and
  dark, a past and a coming outing. The layout above is a proposal: to be confirmed or
  corrected before any code.
- 2026-12-29 (todo): the layout validated by the maintainer ("Ok pour la mise en
  page"), with a screenshot of an event's detail on a phone: "Show Ticket" alone at the
  top left, the name only in the bar, cut. That detail is now part of the story.
