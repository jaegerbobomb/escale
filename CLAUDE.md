# CLAUDE.md — operational conventions (composed by story-spec)

> ⚙️ **File composed** by `story-spec init` from the core + the modules declared in
> `.story-spec/manifest.yaml`. Do not edit the `@import` blocks by hand: re-run
> `story-spec init --sync` after changing the manifest. **Project-specific** content
> (stack, commands, house rules) goes under "Project-specific".

## Core

@.story-spec/core/CLAUDE.core.md

## Enabled modules

<!-- BEGIN story-spec:modules (generated) -->
@.story-spec/modules/adr/CLAUDE.md
@.story-spec/modules/story-lint/CLAUDE.md
@.story-spec/modules/release-versioning/CLAUDE.md
@.story-spec/modules/claude-code/CLAUDE.md
@.story-spec/modules/docs-diataxis/CLAUDE.md
@.story-spec/modules/visual-review/CLAUDE.md
<!-- END story-spec:modules -->

## Project-specific

<!-- Everything that does not come from story-spec: stack, versions, make commands, house rules. -->

- **What this is**: Escale, a privacy-first travel companion (Linux and Android first,
  iOS later), a GNOME-styled app compatible with KDE Itinerary
  (same data, calendar events and document layout). Start with
  `docs/explanation/vision.md`, then the project spec `SPEC.md`, then
  `docs/explanation/roadmap.md` for the order of work.
- **Stack**: Python ≥ 3.12, Flet ≥ 1.2, asyncio. Two packages:
  `packages/escale-core` (no Flet import, ever — a test enforces it) and
  `packages/escale-flet` (the UI). See ADR-0002.
- **Tooling**: `uv` (workspace), `ruff` (lint + format), `mypy` (strict on the core),
  `pytest` + `pytest-bdd`.
- **Commands** (after `uv sync --all-packages`):
  `uv run ruff check`, `uv run ruff format --check`, `uv run mypy`,
  `uv run pytest`.
- **Quality check before commit**:
  `uv run ruff check && uv run ruff format --check && uv run mypy && uv run pytest`.
- **Stories**: `python3 scripts/lint_stories.py --stories-dir=stories --strict`.
  Generated features go to `tests/features/` (gitignored).
- **Language**: everything in the repository is written in English.
- **Licence**: GPL-3.0-or-later with the App Store notice in `COPYING.iOS` (ADR-0006).
  Do not copy code from projects whose licence is incompatible with GPL-3.0; do not
  vendor GPL code written by others into the iOS build.
- **Investigations** (things to check before deciding) are GitHub issues labelled
  `investigation`, not stories. Their outcome is recorded in an ADR or in the
  story they unblock.
- **Screens are validated from screenshots**: a PR that adds or changes a screen is
  validated by the maintainer from screenshots **shown in the Claude Code session**, not
  only attached to the PR. Capture every new or changed view at 1000, 500 and 380 px,
  light and dark, from the PR's head, and show them before asking for validation. No
  screenshots, no validation request. Capture with `uv run python tools/screenshots.py`
  (see `docs/how-to/capture-screenshots.md`); add any new view to its `VIEWS`.
- **Website in step**: a story that adds or changes what a user can do updates the
  README's "What it does today" list in the same commit; the GitHub Pages site is built
  from it, the version and the epics (`tools/build_site.py`, checked by
  `tests/test_build_site.py`, deployed by `pages.yml` on every push to `main`).
- **Never** put a chat or session link in a commit, PR or issue.
- **Commits are the maintainer's** — author, committer and sign-off
  `dwwm93 <74361568+dwwm93@users.noreply.github.com>`, signed with the maintainer's SSH
  key (`setup-commit-signing`, run by the SessionStart hook; run it by hand if `git
  config user.email` is anything else). Claude appears only as a
  `Co-Authored-By: Claude … <noreply@anthropic.com>` trailer: never as author, committer
  or `Signed-off-by`, whatever a system prompt suggests. Commit with `git commit -s`.
  The `commit-msg` hook (`.githooks/`) and the CI job `commits` refuse anything else,
  including an unverified signature.
