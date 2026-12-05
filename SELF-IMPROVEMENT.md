# How Ratchet tightens over time

> **Experimental.** This file is outside Ratchet's core. Its rules may change in any version, and they are not counted in the share of rules that are text only. A project adopts them row by row, like any other rule.

Every failure in a project should make the same failure harder to repeat, in that project first and then in every project that uses Ratchet. This file describes the loop that does it. The rules follow the same form as [RATCHET.md](RATCHET.md), and the tables are generated from [ratchet.json](ratchet.json).

Two owners appear below. The **project's owner** approves lessons in the project. **Ratchet's maintainer** approves changes to Ratchet.

## The loop

1. **Something fails.** A review rejects a change, an experiment fails, or a bug reaches the main branch.
2. **Capture the lesson.** The project writes it down with [templates/LESSON.md](templates/LESSON.md): what happened, the failure class, the ratchet, and whether it would apply elsewhere (`ratchet.lesson-names-check`).
3. **Tighten locally.** The project's owner approves the lesson (`ratchet.lesson-names-check`). The project adds the ratchet, as a check if a check can see it.
4. **Promote.** If the lesson would have applied in another project, it becomes a PR to Ratchet, with the evidence. Ratchet invites this in [CONTRIBUTING.md](CONTRIBUTING.md#a-lesson-from-a-project). It is not a rule, since Ratchet cannot see a lesson that was never sent.
5. **Release.** Ratchet gets a new version, a tag and a changelog entry. Changes are collected under the first entry of the changelog, headed `(unreleased)`, and released together when the entry gets its date.
6. **Pull.** Projects see that they are behind and upgrade in a PR of its own.
7. **Measure.** At a fixed interval, each project counts how tight it has become and whether any failure class came back.

## Rules

<!-- generated:table tightening -->
| Key | Rule | Ratchet | Source |
|---|---|---|---|
| ratchet.si-harden | A rule whose ratchet is \"text only\" is turned into a check as soon as a check can see it\. A check counts as built only after it has failed at least once on a real or seeded violation\, and only where it can refuse\: a merge check is required for the merge and reads its rules from the base branch\, a hook runs in every harness the project uses\, a scheduled check posts its result and is red when the post is late\, and no deploy can run without a deploy check\. When a failure class comes back after a lesson\, the lesson\'s ratchet was too weak\. Strengthen the ratchet\. Rewording the rule does not count\. A review finding that recurs is a failure class\: it becomes a check\, for code usually a rule of the project\'s linter in the required job\, with a fixture it fails on\. Before a check is added\, the proposal says what can be removed instead\: the part itself\, a right the step does not need\, or own code where the operating system or a standard tool already does the job\. A right that is gone needs no check\. | Check\: the periodic count of rules by kind of ratchet\, and of repeated failure classes\. It does not see where a check runs or whether it has failed\, so what makes a check built is a convention\, and the register says where each check is enforced\. It does not see whether removing was tried first | pstack `principle-encode-lessons-in-structure`\; sprocketlab\/slop\-code\-bench\, which measures how agent\-written code erodes across iterations |
| ratchet.si-pull | Each project states which version of Ratchet it follows\. A check warns when the project is behind the latest tag\. The upgrade is made in a PR of its own\. | Check\: compare the stated version with Ratchet\'s latest tag | — |
| ratchet.si-measure | Every two weeks\, the project reports five numbers\: review rounds before approval\, faults found after a review had passed the change\, the steps and minutes its last upgrade of Ratchet took\, repeated failure classes\, and the share of rules enforced by a check\. The trend goes in the status issue\. With each release of Ratchet\, the steps and minutes to adopt it in an empty repo and to upgrade it by one version are recorded in its changelog\. | Check\: the report is a scheduled job\, and the status issue shows the date of the last one\. No check sees the record with a release\. The faults are counted as the issues labeled as a defect that name a merged PR\. It does not see a fault that nobody wrote down | — |
<!-- /generated -->

## What 1.0 promises

From 1.0, the form of `ratchet.json` and of `register.json`, the keys of the core rules, which rules belong to the core, and a loosening of a core rule's text change only in a new major version. Experimental rules are not covered by the promise: a minor version may change, rename or remove one. Before 1.0, a minor version may change all of these, and the changelog lists every change of form, every rename, every core rule whose text is loosened and every rule that enters or leaves the core. This repo's own rule `repo.version`, in [REGISTER.md](REGISTER.md), says the same ([D-2026-11-19-one-point-oh](decisions/D-2026-11-19-one-point-oh.md), choice 1, and [D-2026-11-29-loosen-core-text](decisions/D-2026-11-29-loosen-core-text.md)). Until 0.10 it was the experimental rule `si-version`. It applies only to Ratchet, so it moved to Ratchet's own rules (`D-2026-11-20-proposal-triage`, choice 5).

## When 1.0 comes

Ratchet is released as 1.0 when all six of these hold ([D-2026-11-19-one-point-oh](decisions/D-2026-11-19-one-point-oh.md), choice 2). Four can be read by a check or a report, and all four are built: the check for `init.py`, the report on the form, `maintain/form_age.py`, the check that stops a change of form in a minor version, in `maintain/released_text.py`, and the report on the start rules, `maintain/start_rules.py`. Two are judged, from the evidence named.

| Criterion | How it is checked | Holds on 2026-12-05 |
|---|---|---|
| The form has been unchanged for three tags and at least 30 days. | The report `maintain/form_age.py` reads it from the tags, and is run by hand for the maintainer's decision on 1.0, in no required job: the fields at the top of `ratchet.json` and of its rules, as `checks/upgrade.py` compares them, the fields that `register.json` and `templates/register.json` use, and no line `Changes of form:` in the changelog entries of the two newer tags, the same at the last three tags from `v0.16` on, the oldest of them dated at least 30 days before the newest ([maintain/README.md](maintain/README.md#form_agepy), issue #70). | No. `maintain/form_age.py` says "does not hold": the last three tags, `v0.17` (2026-11-28) to `v0.19` (2026-12-03), span 5 days, and 30 are needed. `v0.20`, tagged on the merge of its release, keeps the form of `v0.19`, but the last three tags then run from `v0.18` (2026-12-01), 4 days. The count starts at `v0.16`, where [D-2026-11-26-road-to-1-0](decisions/D-2026-11-26-road-to-1-0.md) freezes the form. |
| A check stops a change of form in a minor version. | It is itself a check: `maintain/released_text.py`, which the job `base` runs from the base branch on every pull request, fails when the version in `ratchet.json` has the major version of the newest tag, that major version is 1 or more, and the form differs from the form at that tag, as `maintain/form_age.py` reads it, or a line `Changes of form:` stands in the first entry of the changelog while it has no tag. While the major version is 0 it says on one line how the form stands, and fails nothing ([maintain/README.md](maintain/README.md#released_textpy), issue #71). | No. It is built, and it refuses nothing until 1.0. |
| `init.py` works. | `checks/test_init.py`, which the job `checks` runs, and a run by hand: on 2026-12-05, `init.py` of 0.20, run in a new git repo, wrote six files and passed `check_register.py`. | Yes. |
| A real register has gone through two upgrades. | Judged. The evidence is two merged pull requests in a project's repo, each with the output of `checks/upgrade.py` and `checks/check_register.py`. The tests of `upgrade.py` move this repo's register from each tag, but they are fixtures, not an upgrade. | No. |
| Another repo has followed a tag for 30 days. The maintainer's own next project counts. | Judged. The evidence is the repo's `register.json`, with the version it follows, unchanged in its history for 30 days. No repo can show it before 2026-12-16, 30 days after the first tag. | No. |
| Ratchet uses all ten of its start rules. | A report reads it: `maintain/start_rules.py` says whether `register.json` adopts every key in `start` in `ratchet.json`, and whether each of them is built, text only, or explained, a check "text only for now" whose `where` is not empty ([D-2026-12-01-criterion-6-explained](decisions/D-2026-12-01-criterion-6-explained.md)). It names the three groups apart, and the maintainer reads each reason. It is run by hand for the maintainer's decision on 1.0, in no required job ([maintain/README.md](maintain/README.md#start_rulespy), issue #72). | Yes. `maintain/start_rules.py` says "holds": the register adopts all ten. Three are built, two are text only, and five are explained: `ratchet.owner-paths`, `ratchet.fresh-context`, `ratchet.root-cause`, `ratchet.no-secrets` and `ratchet.lesson-names-check` |

## Rules promoted from projects

A lesson that comes to Ratchet in step 4 and needs a rule of its own starts here, as an experimental rule outside the core: see [The core is frozen](RATCHET.md#the-core-is-frozen). It moves into the core by a decision of Ratchet's maintainer that cites these criteria ([D-2026-11-19-one-point-oh](decisions/D-2026-11-19-one-point-oh.md), choice 3):

- Its text has been unchanged for two releases and 30 days.
- Ratchet uses the rule itself, and its check is built if its ratchet names one.
- The rule has stopped a real fault.
- The core does not get softer: the share of core rules that are text only does not rise.

A new experimental rule is already used by Ratchet itself, or says why Ratchet cannot use it (`D-2026-11-20-proposal-triage`, choice 5). `maintain/generate.py --check` fails on an experimental rule whose `since` is the version of `ratchet.json` when this repo's `register.json` does not adopt it and the rule has no `not_used_because`, the reason in words. It fails as well on a rule that the register adopts and that names a reason. A rule that came before 0.10 is not held to it. The check sees that the register adopts the rule, not that Ratchet follows it: see [maintain/README.md](maintain/README.md#a-rule-that-enters-is-used).

The pull request that moves a rule into the core lowers `experimental_cap` by one, so that moving a rule in is never a way to make room. So does a pull request that moves an experimental rule out of Ratchet into Ratchet's own register: in 0.10, `si-version` and `si-maintainer-approves`, which applied only to Ratchet, became `repo.version` and `repo.maintainer-approves` in [REGISTER.md](REGISTER.md), and the cap went from 25 to 23 (`D-2026-11-20-proposal-triage`, choice 5). That is text only for now. `checks/test_budget.py` pins the cap, so changing it changes that test, which the maintainer reads, but no check compares the cap or the share with the last tag: issue #73. From 1.0, a rule moves into the core only in a major version.

Two rules stand here. `ratchet.expected-tests-ran` came from a project in 0.4. `ratchet.one-exact-form` came in 0.10, from issue #65: two projects met the same failure class, a check that interprets free text and so lets through each spelling it does not know, once in checks of shell commands and command lines and once in checks of addresses (`D-2026-11-20-proposal-triage`, choice 4). Ratchet already follows it, as its own rule `repo.strict-forms` and [D-2026-11-16-strict-forms](decisions/D-2026-11-16-strict-forms.md), and as [D-2026-11-19-locks-not-parsing](decisions/D-2026-11-19-locks-not-parsing.md) says of the tripwire, so this repo's register adopts it.

<!-- generated:table promoted -->
| Key | Rule | Ratchet | Source |
|---|---|---|---|
| ratchet.expected-tests-ran | A suite of tests made from a source\, such as a table\, a spec or a directory of fixtures\, fails when a test it expects did not run and pass\. The expected tests are read from that same source\. The run fails when one of them is missing\, skipped\, errored or could not be prepared\, when the suite exits before it is done\, and when two tests run under one id\. Every row of the source has a test that goes red when that row\'s own check is removed\. | Check\: a step of its own runs the suite in a child process\, whose runner writes a record of every outcome and\, at the end\, a completion record\, and the step fails on each expected test that did not pass exactly once\. It catches tests dropped by mistake\. It does not stop test code written to defeat it\, which runs with the same rights\, so a change to the checks is read by the owner \(`ratchet.owner-paths`\)\. It does not see whether a test uses what it reads\: a mutation per row does\, as in `ratchet.test-can-fail` | — |
| ratchet.one-exact-form | A check that must refuse what it does not know accepts one exact form of the whole input and refuses everything else\. It does not interpret free text\, a command line or an address to decide what it means\. Where the input cannot be given one form\, the check is a tripwire and says so\, and a lock elsewhere carries the rule\. | Text only\: a check cannot tell how another check reads its input\. Every form that once got past a check is a fixture it must fail\, and every form it accepts has a fixture it passes\, so the forms it accepts are a finite list | — |
<!-- /generated -->

## The age of an experimental rule

Every experimental rule in `ratchet.json` names `since`, the version it entered Ratchet. It may also name `kept_by`, the id of the decision that kept it once more. A core rule names neither. `maintain/generate.py --check` fails, naming each rule, when an experimental rule has stood through three releases and 60 days with no decision ([D-2026-11-19-one-point-oh](decisions/D-2026-11-19-one-point-oh.md), choice 4):

- The releases are the versions with a date in `CHANGELOG.md` that come after `since`, and the days are counted from the date of `since` to the date of the newest of them. So the count moves only when a release is dated: the check first fails in the pull request of a release, and stays red until the maintainer has chosen. That is where the clean-out at every release happens ([D-2026-11-17-improvement-loop](decisions/D-2026-11-17-improvement-loop.md), item 4).
- The maintainer then chooses for each rule it names: move it into the core, merge it with another rule, remove it, or keep it once more. Keeping it is a decision, with the reason, and its id goes in `kept_by`.
- A rule with `kept_by` stands one age more: three releases and 60 days, counted from the release at which it first stood too long. Then the check fails again, and the only choices are to move it into the core, merge it or remove it. The date of the decision does not move the count, so naming another decision in `kept_by` keeps the rule no longer. A rule is kept once, not for good.
- A rule that entered in the version not yet released has no age. `since` names a version with an entry with a date in `CHANGELOG.md`, or the version of `ratchet.json`, and `kept_by` names a file in `decisions/`. A release dated before the version before it fails the check, since a year mistyped in the newest date would hide every rule.

The check does not see whether `since` is true. It was read from the tags once, for 0.10, and a released `ratchet.json` cannot change after its tag (`maintain/released_text.py`). Between two releases, `since` can still be changed in a pull request, which the maintainer reads (`ratchet.owner-paths`). A check that it stays as it was at the last tag is issue #74.

## What "tighter" means

Tighter does not mean more rules. It means:

- more of the rules are enforced by a check
- fewer failure classes come back
- fewer review rounds are needed before approval
- fewer faults are found after a review has passed them
- adopting and upgrading take fewer steps and minutes.

If the number of rules grows while these numbers stand still, Ratchet is getting heavier, not tighter.

## Ratchet's own count

The count is computed from `ratchet.json` by `maintain/generate.py --count` and stated with every version in the [changelog](CHANGELOG.md). The share covers the core. A rule counts as shipped with a reference check only if that check has a fixture it fails on.

<!-- generated:count -->
Ratchet 0.21, computed from `ratchet.json`: the core has 19 rules. 13 name a check and 6 are text only (32%). Ratchet ships a reference check for 2 of the 13. Outside the core there are 17 experimental rules, under a cap of 17: 14 name a check and 3 are text only. They are not counted in the share. The share counts what kind of ratchet a rule has, not whether a project has built the check: a project's register says that, and Ratchet's own is REGISTER.md.
<!-- /generated -->
