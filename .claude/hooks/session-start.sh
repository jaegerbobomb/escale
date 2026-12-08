#!/usr/bin/env bash
# Prepares a remote Claude Code session (module `claude-code`). Idempotent.
set -euo pipefail
[ "${CLAUDE_CODE_REMOTE:-}" = "true" ] || exit 0
cd "${CLAUDE_PROJECT_DIR:-$(pwd)}"
if [ -f pyproject.toml ] && command -v uv >/dev/null 2>&1; then
  uv sync --all-packages --extra barcodes >/dev/null  # the barcode reader (S026a)
fi
# Commits are the maintainer's: identity, sign-off and SSH signature (CLAUDE.md).
# The environment rewrites ~/.gitconfig when a session (re)starts, possibly after this
# hook: the identity and the signing setup are copied into the repository's own config,
# which wins over ~/.gitconfig and is left alone.
if command -v setup-commit-signing >/dev/null 2>&1; then
  if setup-commit-signing >/dev/null 2>&1; then
    for key in user.name user.email user.signingkey gpg.format gpg.ssh.program \
      gpg.ssh.allowedSignersFile commit.gpgsign; do
      value=$(git config --global --get "$key") && git config --local "$key" "$value"
    done
  else
    echo "setup-commit-signing failed: commits would not be signed" >&2
  fi
fi
git config --local core.hooksPath .githooks
