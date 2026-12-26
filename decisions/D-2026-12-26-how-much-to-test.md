# D-2026-12-26-how-much-to-test: AGENTS.md says how much an agent tests its own change

- Date: 2026-12-26
- Decided by: Ratchet's maintainer
- Kind: decision (D)
- Replaces: none
- Amends: none
- Ends: none

## Question

The control room put this in the chat on 2026-12-26, in Swedish, as the second of two choices:

> Ska jag lägga in testregeln i ratchets `AGENTS.md`, i en egen PR efter 0.22? Agenterna kör då testerna för det som ändrats under arbetet, och hela sviten en gång på den head som granskas. Ändringar i kontroller och svårfångade buggar undantas. *Rek: ja.*

It stood again, shortened, as the fourth of the four choices that the answer below was given to:

> Testregeln i `AGENTS.md`, i en egen PR efter 0.22. *Rek: ja.*

Translation:

> Shall I put the testing rule in ratchet's `AGENTS.md`, in a pull request of its own after 0.22? Agents then run the tests for what changed while they work, and the full suite once at the head that is reviewed. Changes to checks and bugs that are hard to catch are exempt. *Recommendation: yes.*

> The testing rule in `AGENTS.md`, in a pull request of its own after 0.22. *Recommendation: yes.*

## Answer

> ok kör på rek

Translation: ok, go with the recommendation.

## What follows

- `AGENTS.md` says it in one paragraph under "Before you say it is done". It is a working rule of this repo, not a rule of Ratchet, and no register row changes.
- The full suite runs again when the head moves, since `ratchet.evidence-before-done` asks for a run on the head that a claim is about.
- (P) Issue #358 says what takes the paragraph out again.
