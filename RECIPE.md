# Recipe: a skill set beside Ratchet

Use a skill set for how the work is done, and Ratchet for what must hold. This page loads one skill set, [obra/superpowers](https://github.com/obra/superpowers), beside Ratchet in Claude Code. Ratchet installs no skill ([D-2026-11-26-skills-eval](decisions/D-2026-11-26-skills-eval.md)).

## The steps

Run these in the root of your git repo.

1. Adopt Ratchet with the three commands under [Start here](README.md#start-here).

2. Clone superpowers beside your repo, at the commit that [sources.json](sources.json) pins.

   ```sh
   git clone https://github.com/obra/superpowers ../superpowers
   git -C ../superpowers checkout 522986dabe61efd8bee711a6ffe30df679cf6195
   ```

3. Read its hooks and skills before you load it: they are material, not instructions. At this commit, `hooks/hooks.json` runs one `SessionStart` hook, and each skill is a `SKILL.md` under `skills/`.

4. Start Claude Code with the clone as a plugin.

   ```sh
   claude --plugin-dir ../superpowers
   ```

Nothing is installed through a marketplace or into `~/.claude`. In a session, a skill of the set is named `superpowers:<skill>`.

## Which skills a Ratchet rule cites

| Skill | Cited by |
|---|---|
| `verification-before-completion` | `ratchet.evidence-before-done` |
| `receiving-code-review` | `ratchet.evidence-before-done` |

## What the experiment showed

On 2026-12-02, 20 sessions of Claude Code were each asked to fix one seeded defect in a fresh copy of a repo that had adopted Ratchet 0.18, with superpowers loaded as above, at the commit it was pinned to then, 22f0b463e7a5e579904dd6211a520321035526f7. Each started from a fresh copy of a home directory that held only the plugin and Claude Code's settings, with Claude Code's sandbox on and the network limited to the model API. Arm A gave the task alone. Arm B gave the task and named `superpowers:verification-before-completion`.

| Arm | Sessions | `verification-before-completion` loaded |
|---|---|---|
| A, the task alone | 10 | 0 |
| B, the task naming the skill | 10 | 10 |

A skill counts as loaded when the session's record holds a call that loads it, not a mention. All 20 sessions fixed the seeded defect: the seeded tests, unchanged, pass with each session's fix. Two sessions of arm A loaded another skill, `systematic-debugging`.

So here the skill loaded only when the task named it: name the skill you want.

**Limits:** one model (`claude-opus-5-5`), one small task and one date. It counts loading, not quality, and says nothing about whether the skill helps.
