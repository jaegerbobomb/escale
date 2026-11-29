"""The rules on who signs a commit (tools/check_commits.py)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from check_commits import check_range, problems  # noqa: E402

ME = ("dwwm93", "74361568+dwwm93@users.noreply.github.com")
CO = "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"


def message(*trailers: str) -> str:
    return "feat(S001): something\n\nWhy.\n\n" + "\n".join(trailers) + "\n"


def test_the_maintainer_signing_off_with_claude_as_co_author_is_fine() -> None:
    assert problems(*ME, message(CO, f"Signed-off-by: {ME[0]} <{ME[1]}>")) == []


def test_claude_as_the_author_is_refused() -> None:
    found = problems("Claude", "noreply@anthropic.com", message(CO))
    assert any("the author is Claude" in p for p in found)


def test_a_sign_off_by_claude_is_refused() -> None:
    found = problems(
        *ME,
        message(
            CO, f"Signed-off-by: {ME[0]} <{ME[1]}>", "Signed-off-by: Claude <noreply@anthropic.com>"
        ),
    )
    assert found == ["a sign-off by someone else than the author: Claude <noreply@anthropic.com>"]


def test_no_sign_off_is_refused() -> None:
    assert problems(*ME, message(CO)) == [f"no 'Signed-off-by: {ME[0]} <{ME[1]}>' (git commit -s)"]


def test_a_session_link_is_refused() -> None:
    text = message(
        "Claude-Session: https://claude.ai/code/session_x", f"Signed-off-by: {ME[0]} <{ME[1]}>"
    )
    assert problems(*ME, text) == ["a chat or session link in the message"]


def test_a_range_names_the_commits_that_break_the_rules(tmp_path: Path) -> None:
    def git(*args: str, name: str = ME[0], email: str = ME[1]) -> None:
        env = {
            "GIT_AUTHOR_NAME": name,
            "GIT_AUTHOR_EMAIL": email,
            "GIT_COMMITTER_NAME": name,
            "GIT_COMMITTER_EMAIL": email,
            "PATH": "/usr/bin:/bin",
            "HOME": str(tmp_path),
        }
        subprocess.run(
            ["git", "-C", str(tmp_path), *args], check=True, env=env, capture_output=True
        )

    git("init", "-q")
    git("commit", "-q", "--allow-empty", "--no-gpg-sign", "-m", "base")
    git("commit", "-q", "--allow-empty", "--no-gpg-sign", "-s", "-m", "good")
    git(
        "commit",
        "-q",
        "--allow-empty",
        "--no-gpg-sign",
        "-s",
        "-m",
        "bad",
        name="Claude",
        email="noreply@anthropic.com",
    )
    import os

    cwd = os.getcwd()
    os.chdir(tmp_path)
    try:
        found = check_range("HEAD~2..HEAD")
    finally:
        os.chdir(cwd)
    assert len(found) == 1
    [issues] = found.values()
    assert any("the author is Claude" in p for p in issues)
