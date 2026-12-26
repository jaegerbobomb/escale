"""The project website (GitHub Pages) stays in step with the repository."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import build_site  # noqa: E402


@pytest.fixture(scope="module")
def page(tmp_path_factory: pytest.TempPathFactory) -> str:
    out = tmp_path_factory.mktemp("site") / "site"
    build_site.build(out, screenshots=False)
    return (out / "index.html").read_text(encoding="utf-8")


def test_the_version_is_the_repository_s(page: str) -> None:
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    assert f"version {version}" in page


def test_everything_the_readme_lists_is_on_the_site(page: str) -> None:
    features = build_site.readme_features(ROOT / "README.md")
    assert len(features) >= 20
    for title, _ in features:
        assert f"<li><b>{build_site._inline(title)}</b>" in page, title


def test_no_placeholder_is_left(page: str) -> None:
    assert not re.findall(r"__[A-Z]+__", page)


def test_a_relative_link_goes_to_github() -> None:
    html = build_site._inline("see [the guide](docs/how-to/x.md) and `code`")
    assert html == (
        'see <a href="https://github.com/jaegerbobomb/escale/blob/main/docs/how-to/x.md">'
        "the guide</a> and <code>code</code>"
    )


def test_every_view_the_page_shows_is_captured_by_the_workflow() -> None:
    workflow = (ROOT / ".github/workflows/pages.yml").read_text(encoding="utf-8")
    views = re.search(r"--views ([^\n]+)", workflow)
    assert views is not None
    assert set(build_site.SHOTS) <= set(views.group(1).split())
