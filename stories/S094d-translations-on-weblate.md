---
id: S094d
title: "Translations on Weblate"
epic: comfort
depends_on: [S094c]
status: done
bdd: false
adr: [17]
updated: "2026-12-27"
---

## User story

> **As a** volunteer, **I want** to translate Escale on Weblate, **so that** Escale comes
> in my language without my writing code.

## Technical description

- A Weblate component on `escale_core/locale/*/LC_MESSAGES/escale.po`, the template
  `escale.pot`; Weblate opens pull requests on this repository, which CI checks as any
  other (the `.mo` compiled by `tools/catalogue.py`, or by Weblate's add-on if it is on).
- The README and the website say how to help translate.
- Needs the maintainer's Weblate account: hosted Weblate (its gratis plan for libre
  projects, not checked) or another instance, the maintainer's choice.

## Acceptance Criteria

- A translation made on Weblate arrives as a pull request whose CI is green.
- The README's "Help translate" points to the project on Weblate.

## Notes

- 2026-12-27 (proposed): last step of S094's split (ADR-0017); waits for the
  maintainer's account.
- 2026-12-27 (todo): validated by the maintainer ("Je valide l'ADR et les stories").
- 2026-12-28 (done): the project is https://hosted.weblate.org/projects/escale, set up
  by the maintainer with Weblate's GitHub app. A Weblate pull request changes only a
  `.po`; rather than compiling `.mo` files in it (a stale `.mo` would fail the check,
  and no bot can sign the maintainer's commits), Escale reads the `.po` and compiles it
  in memory (ADR-0017 amended): no `.mo` is kept. The check now refuses a `.po` that
  cannot be read and a translation with a placeholder its English text lacks (a
  `{nom}` for `{name}` would crash Escale at `.format`). A new language started on
  Weblate is offered as soon as its `.po` is merged; its Babel data must then be kept
  in the APK (`packaging/android/pyproject.toml`), which `tests/test_catalogue.py`
  points out. Not yet seen: a real pull request from Weblate (none translated yet).
