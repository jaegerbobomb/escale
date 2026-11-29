"""S058a — a release's notes are its version's section of CHANGELOG.md."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from changelog_section import section  # noqa: E402

CHANGELOG = """# Changelog

Intro.

## [Unreleased]

## [0.43.0] - 2026-11-30

### Added
- S069: the app password is kept on a phone.

## [0.42.0] - 2026-11-29

### Added
- S013: an Android test build.

[Unreleased]: https://example.org/compare/v0.43.0...HEAD
[0.43.0]: https://example.org/compare/v0.42.0...v0.43.0
"""


def test_the_section_of_a_version() -> None:
    assert section(CHANGELOG, "0.43.0") == (
        "### Added\n- S069: the app password is kept on a phone."
    )


def test_the_last_section_stops_before_the_links() -> None:
    assert section(CHANGELOG, "0.42.0") == "### Added\n- S013: an Android test build."


def test_an_unknown_version_has_no_section() -> None:
    assert section(CHANGELOG, "9.9.9") == ""


def test_the_real_changelog_has_the_current_version() -> None:
    version = (ROOT / "VERSION").read_text().strip()
    assert section((ROOT / "CHANGELOG.md").read_text(), version)
