"""Approximate exchange rates for the border card (S049b), shipped with Escale.

``data/rates.csv`` gives the units of each currency for one euro: the euro's fixed
parities, and the ECB's reference rates as fetched when the app was built
(``tools/rates_from_ecb.py``). Nothing is asked from the device; a rate is approximate
by nature. A cross rate goes through the euro.
"""

from __future__ import annotations

import csv
import functools
from collections.abc import Mapping
from dataclasses import dataclass
from importlib import resources


@dataclass(frozen=True)
class Rates:
    table: Mapping[str, tuple[float, str | None]]
    """Currency -> (units for one euro, date of the rate or ``None`` when fixed)."""

    @staticmethod
    @functools.cache
    def shipped() -> Rates:
        text = resources.files("escale_core").joinpath("data/rates.csv").read_text()
        return read_rates(text)

    def per_euro(self, currency: str) -> float | None:
        if currency == "EUR":
            return 1.0
        found = self.table.get(currency)
        return found[0] if found else None

    def date(self, currency: str) -> str | None:
        found = self.table.get(currency)
        return found[1] if found else None


def read_rates(text: str) -> Rates:
    """The rates of a table in ``rates.csv``'s format; a row not understood is skipped."""
    rows = csv.DictReader(line for line in text.splitlines() if not line.startswith("#"))
    table: dict[str, tuple[float, str | None]] = {}
    for row in rows:
        try:
            rate = float(row["per_euro"])
        except (KeyError, TypeError, ValueError):
            continue
        if rate > 0 and row.get("currency"):
            table[row["currency"]] = (rate, row.get("date") or None)
    return Rates(table)


def _amount(value: float) -> str:
    if value >= 100:
        return f"{int(value + 0.5):,}"  # half up, not round()'s half to even
    if value >= 10:
        return f"{value:.1f}".rstrip("0").rstrip(".")
    return f"{value:.2f}"


def rate_line(rates: Rates, left: str, entered: str) -> str | None:
    """``1 EUR ≈ 656 XOF``: one unit of the currency left in the one entered, or the
    other way round when that one is worth more, so that the number is not a fraction;
    ``None`` without both rates."""
    a, b = rates.per_euro(left), rates.per_euro(entered)
    if a is None or b is None or left == entered:
        return None
    value = b / a
    if value >= 1:
        return f"1 {left} ≈ {_amount(value)} {entered}"
    return f"1 {entered} ≈ {_amount(1 / value)} {left}"
