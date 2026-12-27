"""S094a — every date the user reads is written by one module (ADR-0017)."""

from __future__ import annotations

import re
from datetime import date, datetime
from pathlib import Path

from escale_core.i18n import date_range, day, day_month, full_date, long_day

WED = datetime(2026, 7, 8, 13, 0)


def test_days_and_dates_read_as_today() -> None:
    assert day(WED) == "Wed 8 Jul"
    assert long_day(WED) == "Wed 8 Jul 2026"
    assert full_date(WED) == "8 Jul 2026"
    assert day_month(WED) == "8 Jul"
    assert full_date(date(2027, 1, 2)) == "2 Jan 2027"


def test_ranges() -> None:
    assert date_range(WED, datetime(2026, 7, 10)) == "8–10 Jul 2026"
    assert date_range(datetime(2026, 6, 30), datetime(2026, 7, 2)) == "30 Jun – 2 Jul 2026"
    assert date_range(WED, WED) == "8 Jul 2026"


def test_french_is_one_switch_away() -> None:
    """S094c will choose the language; the module already writes it."""
    assert day(WED, "fr") == "mer. 8 juil."
    assert date_range(WED, datetime(2026, 7, 10), "fr") == "8–10 juil. 2026"


def test_no_date_is_written_by_hand_elsewhere() -> None:
    root = Path(__file__).resolve().parents[2]
    english = re.compile(r"_DAYS\b|_MONTHS\b|%a\b|%b\b|%A\b|%B\b")
    found = [
        f"{path.relative_to(root)}:{n}"
        for package in ("escale-core", "escale-flet")
        for path in (root / package / "src").rglob("*.py")
        if path.name != "i18n.py"
        for n, line in enumerate(path.read_text().splitlines(), 1)
        if english.search(line)
    ]
    assert found == []
