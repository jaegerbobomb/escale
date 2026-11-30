---
id: S058a
title: "A GitHub release for each version"
epic: packaging
depends_on: [S013]
status: done
estimate: S
bdd: false
updated: "2026-11-29"
released_in: "0.43.0"
---

## User story

> **As a** user on Android, **I want** each version on the project's Releases page with
> its APK, **so that** I get the app from one fixed link instead of a CI artifact.

## Technical description

- Workflow `release` on every push to `main`: when `VERSION` names a version with no
  `v<version>` tag yet, CI builds the APK (as the `android` job of S013, through a
  shared composite action), creates the tag on that commit and a GitHub release
  "Escale <version>" holding `escale-<version>.apk`, with the version's CHANGELOG
  section as its notes. A push that does not change the version releases nothing.
- Marked **latest** (first marked pre-release, which `releases/latest` ignores; see
  the notes): the APK is signed with the public test key
  (`packaging/android-test-key/`), so it installs over the test builds of pull
  requests, and anyone could sign an APK that replaces it. S058b moves to a private
  key.
- Also runnable by hand (`workflow_dispatch`) for the current version.

## Acceptance Criteria

### Scenario: A version merged

* **Given** a pull request that moves `VERSION` to 0.43.0
* **When** it is merged into `main`
* **Then** the release v0.43.0 holds escale-0.43.0.apk and the 0.43.0 notes

### Scenario: Nothing new to release

* **Given** the release v0.43.0 exists
* **When** a commit that keeps `VERSION` at 0.43.0 reaches `main`
* **Then** no release is made

## Notes

- `bdd: false`: the workflow is checked by its first runs on `main`; the CHANGELOG
  section it uses as notes is extracted by `tools/changelog_section.py`, unit-tested.
- Delivered in 0.43.0; its first run is the merge of this version; checked then.
- 2026-11-30, after the first run: v0.43.0 was published as a pre-release, and GitHub
  leaves pre-releases out of `releases/latest`, the fixed link the maintainer asked
  for (it answered 404). Releases are now marked "latest"; the notes still say the APK
  is a test build signed with the public test key.
