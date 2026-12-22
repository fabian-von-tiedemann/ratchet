# Maintaining Ratchet

The steps for work on this repo that comes up seldom. [AGENTS.md](AGENTS.md) links here, so that a session loads them only when it needs them.

## How to write the changelog

The changelog is for people: someone who uses Ratchet and decides whether to upgrade. From 0.21 on it follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). An agent that needs more reads the pull requests and the repo ([D-2026-12-13-changelog-for-people](decisions/D-2026-12-13-changelog-for-people.md)).

1. **One entry per version, newest first,** headed `## MAJOR.MINOR (YYYY-MM-DD)`, or `(unreleased)` while changes are collected. The release workflow reads this heading, so it stands in place of Keep a Changelog's `## [MAJOR.MINOR] - YYYY-MM-DD`.
2. **"In short" first:** a paragraph that starts "In short:", at most 60 words in plain words: what changes for a project that uses Ratchet, and what it must do, if anything.
3. **Changes of form, if any,** under the line "Changes of form:", each saying what to do. A change of form is anything a register or a data file must follow to keep passing.
4. **The changes, grouped by type** under `### Added`, `### Changed`, `### Deprecated`, `### Removed`, `### Fixed` and `### Security`, in that order, each only when it has a change. One bullet per change, one sentence of at most 40 words, with its pull request linked at the end. Say what a rule now asks in plain words, and give its key after.
5. **Only what a project sees.** A change that only this repo's own checks, scripts or process see stays out: its pull request holds it. So do the reasons, the cases and the review.
6. **The cost to adopt and upgrade,** at a release, under `### Cost to adopt and upgrade`: a short table of steps and minutes for `ratchet.si-measure`. How it was measured stays in the release's pull request.
7. **The generated count stands last.**

Released entries stay as they were released. From 0.17 on, `generate.py --check` fails on an entry with no "In short", an "In short" over 60 words or a bullet over 40 (`repo.short-pages`). The rest of the form is text only.

## How to release a version

A release is a pull request of its own, merged only on the maintainer's word. It reads the first entry of the changelog once more as an adopter would, so that "In short" is true of the whole entry and no change stands twice. It replaces `(unreleased)` in the first heading of [CHANGELOG.md](CHANGELOG.md) with the date, records in the new version's entry of the changelog the steps and minutes to adopt Ratchet in an empty repo and to upgrade by one version (`ratchet.si-measure`, [D-2026-11-21-inventory-and-easy-upgrade](decisions/D-2026-11-21-inventory-and-easy-upgrade.md)), as a table, and moves the tag that the command in [README.md](README.md) fetches, and the version in the example map of [TRYING.md](TRYING.md), to the new version. Then run `python3 maintain/generate.py`, which writes the rest, among it the same command on the landing page, [docs/index.html](docs/index.html). `generate.py --check` fails until it has. The release workflow tags and releases the version when the pull request is merged. The control room proposes a release when a batch is ready, and a fix for a security fault is released at once. That is text only: no check counts releases.

## How to change the values

The story, the four values and the lines around the principles stand in [values.json](values.json), and nowhere else. Edit it and run `python3 maintain/generate.py`, which writes them into [README.md](README.md) and [RATCHET.md](RATCHET.md), and the four values, in short form, into the landing page. They are text, not rules: no rule stands under a value, and a change to them is the maintainer's decision ([D-2026-11-23-values-and-principles](decisions/D-2026-11-23-values-and-principles.md)).

## How to move a source's pin

Edit [sources.json](sources.json) and run `python3 maintain/generate.py`, which writes the table of sources in [RATCHET.md](RATCHET.md). The list of sources is not part of what is released, so a pin that moves needs no new version.
