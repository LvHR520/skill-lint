---
name: changelog-draft
description: Turn a repo's git log into a Keep-a-Changelog section. Use when the user asks to write release notes, update CHANGELOG.md, or turn a pile of commits into something readable. Reads tags and commit subjects, groups them into Added/Fixed/Changed, and prints the section without touching the file. Not for publishing a release or choosing a version number.
license: MIT
---

# Changelog draft

Reads commits since the last tag and prints one ready-to-paste section.
It never writes to `CHANGELOG.md`; you paste it yourself.

## Steps

1. Find the last tag: `git describe --tags --abbrev=0`.
2. List the commits since then: `git log <tag>..HEAD --pretty=- %s`.
3. Group them into Added / Fixed / Changed, drop merge commits and
   "update readme" noise.
4. Print the section with the version heading left blank.

## Format

The exact heading and bullet order are in
[references/format.md](references/format.md). Follow it; a changelog that
changes shape between releases is harder to diff than no changelog.