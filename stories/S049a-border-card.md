---
id: S049a
title: "Border card: currency, plugs, driving side"
epic: comfort
depends_on: [S010b, S050]
status: done
bdd: true
updated: "2026-12-01"
released_in: "0.56.0"
---

## User story

> **As a** traveller crossing a border, **I want** a card telling me what changes, **so
> that** I am not caught out by plugs, currency or driving side.

## Technical description

- A card in the timeline where the trip enters another country: "Entering United
  Kingdom", then only what differs from the country left: the currency, the plug types
  when some of the previous country's plugs do not fit its sockets (and which), the side
  traffic drives on. Nothing differs: no card (Paris to Brussels: same euro, same plugs,
  same side).
- Plugs fit by a small rule, not by letter equality: a Europlug (C) fits C, E, F, J, K
  and L sockets; the French and German plugs (E, F, mostly the CEE 7/7 hybrid) fit E and
  F sockets; A fits A and B; every other type fits its own. France to Germany needs no
  adapter; France to Switzerland does for E plugs.
- A booking's countries come from its places' `address.addressCountry` (ISO code or
  name, as KItinerary gives it): a journey's departure and arrival, a stay, an event's
  venue, a car's pick-up and drop-off. In time order, a place in another country than
  the last one is a crossing, at that place's time (a journey's arrival).
- The facts come from a local table, `escale_core/data/countries.csv` (name, ISO 4217
  currency, driving side, IEC plug letters), generated from Wikidata (CC0) by
  `tools/countries_from_wikidata.py`: no request at run time. It replaces
  `KItinerary::CountryInformation` (vision).
- The time difference stays S050's clock row, next to the card.

## Acceptance Criteria

### Scenario: Paris to London

* **Given** a train from Paris to London
* **Then** a card at the arrival says "Entering United Kingdom"
* **And** it says the currency is GBP, plugs are type G and traffic drives on the left

### Scenario: Only what changes

* **Given** a train from Paris to Geneva
* **Then** the card says the currency is CHF and type E plugs need an adapter, without the driving side

### Scenario: Nothing changes

* **Given** a train from Paris to Brussels
* **Then** no card is shown

## Notes

- 2026-12-01: child of S049, `todo` on the night delegation. Wikidata's facts were
  spot-checked against what is commonly known for about thirty countries (France C/E,
  United Kingdom G and left, Switzerland C/J, United States A/B, Japan A/B and left).
- 2026-12-01, delivered in 0.56.0: `escale_core.countries` (`border_crossings`, the table
  `data/countries.csv`, 252 countries, from `tools/countries_from_wikidata.py`);
  `clocks.places` now gives each booking's places with their times, for both S050 and
  this story. In the timeline the card sits with S050's clock rows, before them at the
  same time. The plug rule (`FITS`) is from common knowledge, not from a source:
  Europlug C in C/E/F/J/K/L sockets, E and F in each other's, A in B. Explanation:
  `docs/explanation/crossing-a-border.md`.
