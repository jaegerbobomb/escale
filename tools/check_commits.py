"""Check commits against the repository's rules on who signs them.

- The author is a person, never an AI assistant: Claude is a co-author in a
  ``Co-Authored-By`` trailer, never the author or the committer.
- ``Signed-off-by`` (DCO, CONTRIBUTING.md) names the author, exactly; there is no
  sign-off by anyone else.
- No chat or session link (CLAUDE.md).

Used by the ``commit-msg`` hook (``--message-file``, the author from git) and by CI
(``--range``). Whether GitHub verifies the signature is checked in CI only.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys

ASSISTANT_EMAILS = {"noreply@anthropic.com"}
ASSISTANT_NAMES = {"claude"}
SESSION_LINK = re.compile(r"claude\.ai/(code|chat)|Claude-Session:", re.IGNORECASE)
SIGN_OFF = re.compile(r"^Signed-off-by:\s*(.+?)\s*<([^>]+)>\s*$", re.MULTILINE)


def problems(name: str, email: str, message: str, role: str = "author") -> list[str]:
    """Why a commit by ``name <email>`` with ``message`` breaks the rules; empty if it
    does not."""
    found: list[str] = []
    if email.lower() in ASSISTANT_EMAILS or name.strip().lower() in ASSISTANT_NAMES:
        found.append(
            f"the {role} is {name} <{email}>: commits are made by the maintainer "
            "(run setup-commit-signing), Claude goes in Co-Authored-By"
        )
    sign_offs = SIGN_OFF.findall(message)
    if (name.strip(), email.strip()) not in [(n.strip(), e.strip()) for n, e in sign_offs]:
        found.append(f"no 'Signed-off-by: {name} <{email}>' (git commit -s)")
    for n, e in sign_offs:
        if (n.strip(), e.strip()) != (name.strip(), email.strip()):
            found.append(f"a sign-off by someone else than the author: {n} <{e}>")
    if SESSION_LINK.search(message):
        found.append("a chat or session link in the message")
    return found


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def _ident(var: str) -> tuple[str, str]:
    """``GIT_AUTHOR_IDENT`` / ``GIT_COMMITTER_IDENT`` as name and email."""
    match = re.match(r"(.*) <([^>]*)>", _git("var", var))
    return (match.group(1), match.group(2)) if match else ("", "")


def check_message_file(path: str) -> list[str]:
    with open(path, encoding="utf-8") as f:
        message = "\n".join(line for line in f.read().splitlines() if not line.startswith("#"))
    name, email = _ident("GIT_AUTHOR_IDENT")
    found = problems(name, email, message)
    c_name, c_email = _ident("GIT_COMMITTER_IDENT")
    found += [p for p in problems(c_name, c_email, "", "committer") if "committer is" in p]
    return found


def check_range(spec: str) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    shas = _git("rev-list", "--no-merges", spec).split()
    print(f"{len(shas)} commit(s) checked in {spec}", file=sys.stderr)
    for sha in shas:
        fields = _git("show", "-s", "--format=%an%x00%ae%x00%cn%x00%ce%x00%B", sha)
        name, email, c_name, c_email, message = fields.split("\x00", 4)
        issues = problems(name, email, message)
        issues += [p for p in problems(c_name, c_email, "", "committer") if "committer is" in p]
        if issues:
            found[sha[:7]] = issues
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--message-file", help="the commit-msg hook's argument")
    group.add_argument("--range", help="commits to check, e.g. origin/main..HEAD")
    args = parser.parse_args(argv)
    if args.message_file:
        issues = {"this commit": check_message_file(args.message_file)}
    else:
        issues = check_range(args.range)
    issues = {k: v for k, v in issues.items() if v}
    for commit, found in issues.items():
        for problem in found:
            print(f"{commit}: {problem}", file=sys.stderr)
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
