# Handover

Who waits on whom, who acts next, and the order of the work (`ratchet.work-in-issues`). It is replaced, not appended to, after every important event, and repeats no fact that lives elsewhere.

## Read first

Read in the order [AGENTS.md](AGENTS.md#read-first) gives. The state lives in three places:

- [REGISTER.md](REGISTER.md): the rules, and the status of each check.
- The open issues and pull requests: the work and the reviews. Questions for the maintainer have the label `question`.
- [decisions/](decisions/): why. Read a decision when a rule's `source` or a text names it, never the whole directory.

## Who waits on whom

- **A merge** waits on the code owner's approval of the exact head, a reviewer from another model family passing it, and `checks` green ([The main branch](AGENTS.md#the-main-branch)).
- **A change to a check** merges only after two reviewers from two model families pass the same head (`repo.review-classes`), and is built only after its plan was reviewed ([D-2026-11-25-plan-review-before-build](decisions/D-2026-11-25-plan-review-before-build.md)).
- **A pull request that the base branch's checks cannot judge** waits on the maintainer, who merges it by a bypass that the ruleset allows only through a pull request ([The main branch](AGENTS.md#the-main-branch)).
- **A change of the form of `ratchet.json` or `register.json`** waits on the maintainer's word on that change, and restarts the count of the first criterion of 1.0.
- **A release** waits on a release pull request and the maintainer's word ([How to release a version](AGENTS.md#how-to-release-a-version)).
- **`ratchet.owner-paths` and `repo.maintainer-approves`** stay text only until these steps have been tried and recorded:
  1. The ruleset on `main`, read with `gh api repos/fabian-von-tiedemann/ratchet/rulesets` and then `rulesets/<id>`, shows one required approval, the code owner's review required, approvals dismissed on a new push, and the job `checks` required.
  2. The agents' account has the role Write and no more.
  3. A pull request from the agents' account, with its checks green and an approval from that account, cannot be merged before the code owner approves.
  4. After the code owner approves, a new push from the agents' account removes the approval.

## Who acts next

- **The maintainer** approves heads, gives the word for a release, renews the token for approvals, changes settings, and answers the issues labeled `question`.
- **The control room** starts a workspace for the work left, has each head reviewed, posts the verdict, submits the code owner's approval on the maintainer's word, and merges.

## The order of the work toward 1.0

By [D-2026-11-26-road-to-1-0](decisions/D-2026-11-26-road-to-1-0.md), [D-2026-11-26-field-comparison](decisions/D-2026-11-26-field-comparison.md), [D-2026-11-30-adopter-friction-first](decisions/D-2026-11-30-adopter-friction-first.md) and [D-2026-12-01-criterion-6-explained](decisions/D-2026-12-01-criterion-6-explained.md):

1. Criterion 6 as [D-2026-12-01-criterion-6-explained](decisions/D-2026-12-01-criterion-6-explained.md) counts it: `maintain/start_rules.py` and SELF-IMPROVEMENT.md, and the question on `ratchet.fresh-context` and `ratchet.lesson-names-check`.
2. A tried recipe.
3. Questions for the maintainer (Q): #170, and what counts as the first red check in the map-only mode.
4. Follow-ups, when the code they name is touched again: #162, #33, #35 and #21.

After that: the second pull request of the secret scan, every night and over the history, the checks #73 and #74, the proposals and questions among the issues, building `ratchet.irreversible-waits` in every harness, the sandbox trial in #49, and the loop of [D-2026-11-17-pull-and-budget](decisions/D-2026-11-17-pull-and-budget.md).
