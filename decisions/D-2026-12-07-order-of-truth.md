# D-2026-12-07-order-of-truth: where two texts disagree, the register wins, then the decisions, then the handbooks, then the other pages

- Date: 2026-12-07
- Decided by: Ratchet's maintainer
- Kind: decision (D)
- Replaces: none
- Amends: none
- Ends: none

## Question

The control room put two questions to the maintainer in its chat on 2026-12-07, in Swedish, each with three choices and a recommendation for each.

The first question, choice 2 of three. Choices 1 and 3 are left out here, since they concern the control room's own files:

> 2. **Vilken ordning ska gälla när två texter säger olika?** *Rekommendation:* registret går först, sedan besluten, sedan `AGENTS.md` och handböckerna, och sist README och de andra sidorna. Historik som `CHANGELOG.md` och gamla beslut skrivs aldrig om. Där står redan vilket senare beslut som ersätter ett äldre.

Translation:

> 2. **Which order holds when two texts say different things?** *Recommendation:* the register comes first, then the decisions, then `AGENTS.md` and the handbooks, and last the README and the other pages. History such as `CHANGELOG.md` and old decisions is never rewritten. It already says there which later decision replaces an older one.

The second question, choice 3 of three. Choices 1 and 2 are left out here, since they concern the order of the pull requests and the review script's argument, which issue #286 and its pull requests carry:

> 3. **Ska `AGENTS.md` få en mening om kod och kontrollrummets arbetssätt i ordningen, i PR 1?** *Rekommendation: ja.* Meningen: "Code and tests show what is; the register and the decisions say what should be. A gap between them is a finding, never a reason to weaken the text." Arbetssätten som bara står i beslut får en rad om var de bor.

Translation:

> 3. **Should `AGENTS.md` get a sentence on code and the control room's methods in the order, in PR 1?** *Recommendation: yes.* The sentence: "Code and tests show what is; the register and the decisions say what should be. A gap between them is a finding, never a reason to weaken the text." The methods that stand only in decisions get a line on where they live.

## Answer

To the first question:

> ja på alla reks

Translation: yes to all the recommendations.

To the second question:

> ja på dina råd

Translation: yes, on your advice.

## What follows

- `AGENTS.md` gets a section of its own, "Where two texts disagree", after "Read first", with this order, the sentence on code and tests, and a line on where a method of the control room that no register row holds stands.
- The audit in issue #286 used this order. Its findings are fixed in small pull requests that each name the findings they close.
