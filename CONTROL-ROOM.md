# The control room

> **Experimental.** This file is outside Ratchet's core. Its rules may change in any version, and they are not counted in the share of rules that are text only. A project adopts them row by row, like any other rule.

How a long-lived project is run with several AI agents at once: one coordinating session, the control room, and many short-lived workspaces. The rules follow the same form as [RATCHET.md](RATCHET.md): key, rule, ratchet and source. The tables are generated from [ratchet.json](ratchet.json).

## When to use it

Use a control room when more than one agent works on the repo at the same time, or when work continues while the owner is away. A project with one agent and an owner who is present does not need it. The rules in RATCHET.md work without it.

## What it is

The control room is one long-running agent session that holds the project together. It:

- keeps the status and the handover in one place
- starts workspaces for work packages, each with its own issue, branch and worktree
- starts reviews, as deep as the risk of the change (`ratchet.review-by-risk`), and records their outcome
- merges when the checks are green and the review has passed
- writes the owner's decisions down
- brings the owner at most five decisions at a time, each with a recommendation.

Workspaces build. Each one works on one issue, on its own branch, and reports back to the control room with a PR link and the head.

Ways of working that are not rules, such as the phases of a work package, quiet hours and the interval of the wake-up, are in the handbook template, [templates/CONTROL-ROOM-HANDBOOK.md](templates/CONTROL-ROOM-HANDBOOK.md). A project copies what it wants into its own handbook.

The owner does not read every PR. Code is merged on green checks and a passed review by an independent reviewer. The owner reads decisions, changes to the register and every file it names, and changes to the checks, gates and automated reviewers (`ratchet.owner-paths`). A project that wants the owner to read more adds those paths to the list.

## Rules

<!-- generated:table control-room -->
| Key | Rule | Ratchet | Source |
|---|---|---|---|
| ratchet.cr-handover | The status lives in the status issue\. The handover is a short list\: what is running\, what waits on what\, and the next step\. It is replaced after every important event\. When a session grows too long\, a new session starts from the handover\. The agent\'s own memory holds only ways of working and the owner\'s preferences\, never the status of the work\. | Check\: a script writes the handover and the automatic status into the status issue | — |
| ratchet.cr-workspace | A work package gets its own issue \(assignment\, files it may change\, cap in time or cost\, stop rule\)\, its own branch and its own worktree from the main branch\. Building starts only on a work package the owner approved\, and changes only the files it names\. The workspace reports back with the PR link and the head\. A work package whose result will run against something outside the repo\, such as a provider\'s API or a production system\, also names in its issue the first run against that real target and the day it is due\, at most a week into building\. A run against a simulator or a mock does not count\. Until that run\, the stand\-in is built no further than the run needs\; after it\, the stand\-in is compared with what the real target answered\, and corrected\, before more tests are built on it\. The run waits for the owner\'s approval like any experiment that costs money \(`ratchet.ask-the-owner`\)\. | Text only until the project has an issue template with these fields as required\. A check cannot see whether the owner approved the work package\. The first real run and its day are two more of those fields\. A scheduled job could read the day and be red when it has passed with no run recorded in the issue\, as in `ratchet.silence-is-red`\. It does not see whether the run met the real target | — |
| ratchet.review-by-risk | The depth of a review follows the risk of what the PR changes\, read from the paths it changes\. The project lists the paths of its light class and its full class in a file the owner owns\. A test is in the full class even when it is only added to\, because a test runs with the others and can weaken what they cover\. A PR whose paths are all light gets a light review\, from the same reviewer from another model family at a lower effort\. A PR with any path in the full class gets the full review\. A PR that changes a check\'s code\, in the paths the project lists as its checks\, is reviewed by two reviewers from two model families other than the author\'s\, each at the same head\, and it merges only when both have passed that head\. Overall\, scope and architecture assessments run in a fresh context\. If the model a review or an assessment is to run on is unavailable\, the task stops and is reported\. There is no silent switch to another model\. The reviewer tests the PR against what its issue says it must do\, not against any fault at all\. The project lists the kinds of finding that block a merge in the same file the owner owns\. The reviewer marks each finding with a listed kind or as other\. Only a finding of a listed kind blocks\. A finding marked other starts no new round and gets no new test in that PR\: it becomes an issue\, taken in a later PR\, and the PR that was reviewed says so\. | Text only\: the effort of a review and the model it runs on are set where the reviewer runs\, and a check in the repo cannot see them\. Nor can it see who reviewed a head\, or from which model family\. The class could be read from the paths\, but that alone guards nothing\. A review script could see that each finding carries a kind\, but not whether the kind is right | — |
| ratchet.cr-wake | A scheduled wake\-up reads the feed of new PRs\, checks and issues and advances whatever is ready\. The project sets the interval\. When nobody asks anything\, the control room takes the next permitted task\. A blocked task gets its cause written down\, and an independent task is taken instead\. Reporting status alone is not progress\. The control room keeps what it has delegated in a list in a file\, not only in its context\: the workspace or review\, the PR\, the head and when it started\. At every wake\-up it checks that each run on the list is still going or has reported\, and a delegation leaves the list only when its report has been read and acted on\. A workspace that starts a long run in the background keeps its thread alive until the run is done\, and does not end its turn while a run it promised to report on is still going\. | Check\: the schedule exists\, and the status issue shows the time of the last wake\-up and the number of open delegations\. It does not see whether a workspace waited on its run\, and it cannot judge progress | — |
<!-- /generated -->

**The kinds of finding that block.** A list to start from: the change does not do what its issue says; a text claims more than its code does; money, a secret or data can be lost; something is left running or stored outside the repo; a boundary of security or authorization is crossed; a test, a check or a piece of evidence can be green when it should be red. Everything else is marked other.

## What cannot be undone

An agent may go ahead with a step that can be undone, because a mistake there costs a revert. A step that cannot be undone waits for the owner. The rule names six such steps. The first five each need a lock in a place the agent cannot get around, and a hook in the harness is not such a place: a hook that reads the shell can always be shown a spelling it does not know ([D-2026-11-19-locks-not-parsing](decisions/D-2026-11-19-locks-not-parsing.md)). So the hook is a tripwire, and the locks are with the host and in the sandbox. Sending something outside the project has neither: what is sent, and whether it may leave, is the agent's judgment.

<!-- generated:table irreversible -->
| Key | Rule | Ratchet | Source |
|---|---|---|---|
| ratchet.irreversible-waits | An agent goes ahead with a step that can be undone\, and waits on a step that cannot\. A step that cannot be undone goes ahead only with an approval from the owner that names the step and the exact command\, with the last day it holds\. The steps are a force push\, creating or deleting a tag\, creating or changing a release\, deleting outside the working tree\, changing the repository\'s settings\, and sending something outside the project\, such as a message to a person\, a post on another site\, a deploy\, or data to an outside service\. Posts in the project\'s own repos\, and the reviews the owner has set up\, are inside the project\. | Check\: a hook in the agent\'s harness denies\, before it runs\, each of a listed set of usual spellings of the first five steps that no approval names\. It is a tripwire and not a lock\: another spelling gets past it\. The locks sit with the host and the sandbox\: a tag ruleset refuses moving or deleting a tag\, the role of the agents\' account refuses the settings that only an admin may change\, the protection of the main branch refuses a force push to it\, and a sandbox keeps deletion inside the working tree\. Creating a tag or a release\, a force push to another branch\, and the secrets and variables that the role Write may change are caught by the hook alone\. Sending something outside the project is caught by nothing\: a hook would have to guess what is sent | — |
<!-- /generated -->

Where each step is locked, in a project that is set up as Ratchet's own repo is:

| Step | Locked by | Caught by the tripwire |
|---|---|---|
| Moving or deleting a tag | A tag ruleset at GitHub, [templates/tag-ruleset.json](templates/tag-ruleset.json), once the owner applies it. It does not block creating a tag: see [D-2026-11-19-tag-ruleset-scope](decisions/D-2026-11-19-tag-ruleset-scope.md). In Ratchet's own repo, the maintainer applied it on 2026-11-19, and it was read back the same day: see [checks/README.md](checks/README.md#the-tag-ruleset) | Yes |
| Changing a setting that only an admin may change: the settings page, rulesets and branch protection, webhooks and deploy keys, collaborators, topics, and configuring an environment | The role Write of the agents' account. In a repository that a personal account owns, as Ratchet's own is, GitHub's table of roles reserves all of these to its owner ([personal account](https://docs.github.com/en/account-and-profile/setting-up-and-managing-your-personal-account-on-github/managing-personal-account-settings/permission-levels-for-a-personal-account-repository), [environments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments)). In a repository that an organization owns, the table reserves them to the role Admin, except topics, which the role Maintain may manage too ([organization](https://docs.github.com/en/organizations/managing-user-access-to-your-organizations-repositories/repository-roles-for-an-organization)). The role Write may change none of them in either kind of repository | Yes |
| Changing Actions secrets and variables, of the repository or of an environment, Dependabot and Codespaces secrets, and enabling or disabling a workflow | Nothing. The role Write may create, update and delete Actions secrets and variables, on the site and with the REST API, and the REST API asks only for collaborator access ([secrets](https://docs.github.com/en/rest/actions/secrets), [variables](https://docs.github.com/en/rest/actions/variables)). The docs do not reserve the others to an admin either | Yes, alone |
| A force push to the main branch | The ruleset on the main branch, which refuses force pushes and deletion | Yes |
| Creating a tag or a release | Nothing. A tag created by mistake publishes nothing, and the owner can delete it | Yes, alone |
| A force push to another branch | Nothing | Yes, alone |
| Deleting outside the working tree | Nothing yet. It waits on the experiment with a sandbox for the workspaces ([D-2026-11-17-harness-sandbox-risk](decisions/D-2026-11-17-harness-sandbox-risk.md), item 2) | Yes, alone |
| Sending something outside the project | Nothing | No |

The role Write may also change labels. They are not counted as settings: they count as harmless and can be undone ([D-2026-11-19-locks-not-parsing](decisions/D-2026-11-19-locks-not-parsing.md), item 3), although a deleted label disappears from every issue and pull request that had it ([D-2026-11-19-tripwire-and-settings](decisions/D-2026-11-19-tripwire-and-settings.md)).

The tripwire is [checks/tripwire.py](checks/tripwire.py), a `PreToolUse` hook for Claude Code. It denies the cases in [checks/fixtures/tripwire/deny.json](checks/fixtures/tripwire/deny.json), and no others. To use it, a project copies it to `.claude/hooks/tripwire.py`, copies [templates/claude-settings.json](templates/claude-settings.json) to `.claude/settings.json`, and adds `/.claude/ratchet-approvals.json` to `.gitignore`. The owner approves one of the first five steps by adding an entry to `.claude/ratchet-approvals.json`, which starts as [templates/ratchet-approvals.json](templates/ratchet-approvals.json). The hook denies a write to that file by the file tools and by the command spellings in `deny.json`. Another spelling gets past it. A project that upgrades replaces its copy of the hook with the one from the newer Ratchet.

## The review script

The control room starts each review with the review script that two rules in the core lean on: `ratchet.fresh-context` and `ratchet.two-rounds`. What the script must do is in [RATCHET.md](RATCHET.md#the-review-script).

## A day in the control room

1. **Wake up.** Fetch, read the feed and the handover, and go through the list of open delegations: check that each run is still going or has reported (`ratchet.cr-wake`).
2. **Act.** Merge what is green and reviewed. Start reviews for new heads. Send findings to the workspaces. Take the next permitted task.
3. **Decide.** Bring decisions to the owner, at most five, each with a recommendation. Write the answer down as a decision file in a PR.
4. **Hand over.** Replace the handover after every important event.
