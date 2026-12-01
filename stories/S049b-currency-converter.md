---
id: S049b
title: "Currency converter on the border card"
epic: comfort
depends_on: [S049a, S039]
status: proposed
estimate: S
bdd: true
updated: "2026-12-01"
---

## User story

> **As a** traveller entering a country with another currency, **I want** to convert an
> amount, **so that** I know what a price is in my own money.

## Technical description

- A converter on the border card (S049a), as in KDE Itinerary (2025): an amount in one
  currency, the other one below.
- Exchange rates need the network: a source chosen in investigation #9, behind its
  switch in Online services (S039), off until the user turns it on. The last rates are
  kept for offline use, with their date.

## Acceptance Criteria

### Scenario: Convert

* **Given** the rates source is on and the border card says GBP
* **When** the user types 10 GBP
* **Then** the amount in EUR is shown, with the date of the rate

### Scenario: Rates off

* **Given** the rates source is off
* **Then** the card shows no converter and no request is made

## Notes

- 2026-12-01: child of S049, split off because it needs the network.
