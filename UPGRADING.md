# Upgrading to a newer Ratchet

A project states in `register.json` which version of Ratchet it follows. An upgrade moves it to a newer one, in a PR of its own (`ratchet.si-pull`). A new project does not upgrade: it starts with `checks/init.py`, as the [README](README.md#start-here) and [STARTING.md](STARTING.md) say, and so does a project that has an instruction file of its own and no register yet, which `init.py` adopts.

## The command

Run it in the root of your own repo, on a branch of its own, where `.ratchet` is the git clone of Ratchet that the README made.

```sh
python3 .ratchet/checks/upgrade.py register.json
```

It moves `.ratchet` to the latest release, or to the one you ask for with `--to`, and prints what the register must do, the commands to run after, and the commit to pin `.github/workflows/ratchet.yml` to. It fails, and prints no steps, when the register's data does not pass against the version it states: fix that first. What it refuses, the first leg for a register before 0.12, and `--from` for a copy that is not a git clone are in [checks/README.md](checks/README.md#upgradepy).

## Then

1. Do each step it prints in `register.json`.
2. Choose which new rules, if any, the project adopts. They are listed by key under their part, and `--new-rules full` prints the entry of each. Add a rule when a failure shows you need it, not because it is new.
3. Run the commands printed at the end, in order. They print each file to a new one in the directory you run them in and move it into place, so that nothing is written through a link. For an instruction file at `docs/AGENTS.md` the second is `rm -f AGENTS.md.new && python3 .ratchet/checks/check_register.py register.json --print-instructions > AGENTS.md.new && rm -f docs/AGENTS.md && mv AGENTS.md.new docs/AGENTS.md`.
4. Pin `.github/workflows/ratchet.yml` to the commit printed. A project that adopt mode started runs the copy command printed instead, and puts the line printed in place of the old one in its local check script or CI step.
5. A project that adopts `ratchet.irreversible-waits` keeps a copy of `checks/tripwire.py` at `.claude/hooks/tripwire.py`. Replace it with the one in `.ratchet`.
6. Open the PR. Its description holds the output of the command and of the check, and says which new rules the project adopted and why. Every change of form is in `.ratchet/CHANGELOG.md`, in the entries after your old version, and the reason for each change in the entry or the pull request it links.

## Falling behind

`python3 .ratchet/checks/upgrade.py register.json --behind` prints how many releases came after the register's version, and exits 1 when any did. It moves nothing. The workflow template runs it once a week, in the job `behind`. To add it, keep your workflow and its own checks, and copy the `schedule`, the `if` of each job and the job `behind`. Add the `env`, with `RATCHET_COMMIT` set to the commit you pin, of 0.17 or later, since earlier ones lack `--behind`. Then set the `ref` of the job `ratchet` to `${{ env.RATCHET_COMMIT }}`, so one pin moves both. For a report that never fails, add `|| true`.

## What the command does not do

- It does not change `register.json`, `REGISTER.md` or any other file of the project. It changes only `.ratchet`, with git.
- It reaches no network but the origin of `.ratchet`, and only to fetch tags.
- It does not see whether a check marked `built` still exists or works.
- It does not list a rule that only moved to another part of Ratchet.
