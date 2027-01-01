# D-2027-01-01-go-through-instruction-files: at a change of model, a project goes through its instruction files once

- Date: 2027-01-01
- Decided by: Ratchet's maintainer
- Kind: decision (D)
- Replaces: none
- Amends: D-2026-11-22-second-redraw (six more sentences at the end of ratchet.si-harden)
- Ends: none

## Question

`D-2026-12-29-decisions-gathered` left the text for #369 to its pull request. The maintainer said yes to a first text on 2027-01-01. The review of the plan then asked for the agent's memory and for issues, which the comment on #369 names, and the control room found that the first text would have taken out the register's own rules. It put the final text to the maintainer the same day, in Swedish, with the new parts in bold:

> > When a project changes the model its agents run on, it goes through its instruction files once. A line that not every session needs moves to a page read when needed. A line that a check already holds goes out. A line that an agent wrote with no word from the owner goes to the owner or goes out. **This also applies to standing instructions in an agent's memory or in an issue. A rule in the register stays, and so does** a line that guards a step that cannot be undone.
>
> På svenska är det nya:
> - Det en agent har hittat på själv ska till dig eller bort, även när det står i agentens minne eller i ett ärende.
> - Regler i registret står kvar.
>
> Regeln förblir experimentell, och inga tester eller kontroller ändras. Ingen kontroll kan se om genomgången har gjorts, och det kommer att stå i regeln.
>
> **Ska jag bygga #369 med den här texten?** Rek: ja.

Translation of the Swedish:

> In Swedish, what is new is:
> - What an agent has made up itself goes to you or goes out, also when it stands in the agent's memory or in an issue.
> - Rules in the register stay.
>
> The rule stays experimental, and no tests or checks change. No check can see whether the files were gone through, and the rule will say so.
>
> **Shall I build #369 with this text?** Recommendation: yes.

## Answer

> ja

Translation: yes.

## What follows

- `ratchet.si-harden` gets the sentences at its end. It stays experimental, and no rule is added. Its ratchet says that it does not see whether the instruction files were gone through.
- The gain in this repo came from asking whether every session needs a line (#333, #342, #347). A change of model is the occasion to ask, not the cause of the gain.
- #369 also asked about lines written for an older model. That question is left out: it found one line in about 8,700 words.
