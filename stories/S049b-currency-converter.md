---
id: S049b
title: "Approximate exchange rate on the border card"
epic: comfort
depends_on: [S049a]
status: done
bdd: true
updated: "2026-12-01"
released_in: "0.61.0"
---

## User story

> **As a** traveller entering a country with another currency, **I want** an approximate
> exchange rate, **so that** I know roughly what a price is in my own money.

## Technical description

- The border card (S049a) gives the rate next to the currency, from the currency of the
  country left: "Currency: XOF · 1 EUR ≈ 656 XOF". When one unit of the old currency is
  worth less than one of the new, the line turns round ("1 GBP ≈ 1.17 EUR"), so that the
  number is never a small fraction.
- **No request from the device** (decided with the maintainer, 2026-12-01: "embarquée
  c'est bien, pas besoin d'un service en ligne"). The rates ship with Escale in
  `escale_core/data/rates.csv`: units of each currency for one euro, with their date.
  - The euro's fixed parities, which never change: CFA francs (XOF, XAF) 655.957, CFP
    franc (XPF) 119.33174, Comorian franc (KMF) 491.96775, Cape Verdean escudo (CVE)
    110.265, convertible mark (BAM) 1.95583.
  - The European Central Bank's reference rates (about 30 currencies), fetched by
    `tools/rates_from_ecb.py` right before each APK is built in CI; when the ECB does
    not answer, the committed table is kept. A cross rate (GBP to USD) goes through the
    euro.
- A currency missing from the table: the card says the currency only, as before.
- The rate is approximate by nature: the card says "≈". The ECB rates are those of the
  day the APK was built, a few days or weeks old when used; the fixed parities never
  move.

## Acceptance Criteria

### Scenario: Paris to Dakar

* **Given** a flight from Paris to Dakar
* **Then** the border card says "Currency: XOF · 1 EUR ≈ 656 XOF"

### Scenario: The smaller unit first

* **Given** the rates say 0.85 GBP for one euro
* **When** the trip goes from France to the United Kingdom
* **Then** the card says "Currency: GBP · 1 GBP ≈ 1.18 EUR"

### Scenario: No rate known

* **Given** a currency missing from the table
* **Then** the card says the currency only

## Notes

- 2026-12-01: child of S049, split off because it needs the network.
- 2026-12-01: reworked at the maintainer's request ("pour les monnaies c'est bon mais il
  faudrait un taux de change approximatif"; then "embarquée c'est bien"): an approximate
  rate shipped with the app instead of an online converter. No longer depends on S039.
- 2026-12-01, delivered in 0.61.0: `escale_core.rates` (`Rates`, `read_rates`,
  `rate_line`), `data/rates.csv` committed with the fixed parities only (the ECB cannot
  be reached from the session that wrote it), refreshed from the ECB by the "Refresh the
  exchange rates" step of `.github/actions/build-apk` before every APK. S049a's tests
  pass no rates, so that the table's content does not matter to them.
