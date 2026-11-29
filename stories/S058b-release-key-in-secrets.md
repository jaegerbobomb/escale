---
id: S058b
title: "Releases signed with a private key"
epic: packaging
depends_on: [S058a]
status: todo
estimate: S
bdd: false
updated: "2026-11-29"
---

## User story

> **As a** maintainer, **I want** release APKs signed with a key only CI holds, **so
> that** nobody else can publish an APK that installs over Escale.

## Technical description

- The maintainer makes a keystore once (`keytool`, see the how-to) and stores it in
  the repository's secrets; the `release` workflow signs with it, and checks the APK's
  certificate against its fingerprint. Pull request builds keep the public test key.
- Releases are no longer pre-releases. Moving from the test key needs one uninstall
  on each phone (Android refuses an update signed with another key): said in the
  release notes of the first such version.

## Acceptance Criteria

### Scenario: A signed release

* **Given** the release key is in the repository's secrets
* **When** a new version reaches `main`
* **Then** its release APK is signed with that key, not with the test key

## Notes

- Split from S058 on 2026-11-29; waits for the maintainer to make the key on a
  computer (passwords never go through the chat).
