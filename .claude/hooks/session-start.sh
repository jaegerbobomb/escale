#!/usr/bin/env bash
# Prepares a remote Claude Code session (module `claude-code`). Idempotent.
set -euo pipefail
[ "${CLAUDE_CODE_REMOTE:-}" = "true" ] || exit 0
cd "${CLAUDE_PROJECT_DIR:-$(pwd)}"
if [ -f pyproject.toml ] && command -v uv >/dev/null 2>&1; then
  uv sync --all-packages >/dev/null
fi
# Commits are the maintainer's: identity, sign-off and SSH signature (CLAUDE.md).
if command -v setup-commit-signing >/dev/null 2>&1; then
  setup-commit-signing >/dev/null 2>&1 || echo "setup-commit-signing failed: commits would not be signed" >&2
fi
git config core.hooksPath .githooks
