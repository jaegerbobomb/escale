---
id: S094d
title: "Translations on Weblate"
epic: comfort
depends_on: [S094c]
status: todo
estimate: S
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
