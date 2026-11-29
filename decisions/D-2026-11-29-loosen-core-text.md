# D-2026-11-29-loosen-core-text: from 1.0, only a major version loosens the text of a core rule

- Date: 2026-11-29
- Decided by: Ratchet's maintainer
- Kind: decision (D)
- Replaces: none
- Amends: D-2026-11-19-one-point-oh (loosening a core rule's text joins what only a major version does)
- Ends: none

## Question

[D-2026-11-29-sole-owner-bypass](D-2026-11-29-sole-owner-bypass.md) lets a sole owner bypass a red required check when merging a pull request, so the text of the core rule `ratchet.protected-main` is to be loosened. A reviewer from another model family found that `repo.version` does not say whether a minor version may do that. The control room put this question, in Swedish:

> **Frågan till dig: får 0.18 lätta på texten i en kärnregel?**
>
> `repo.version` säger att en minorversion lägger till eller skärper regler. Bara en majorversion får ändra formen, byta nyckel på en kärnregel, eller lägga till och ta bort regler i kärnan. Före 1.0 får även en minorversion göra de sakerna. Att lätta på texten i en kärnregel står ingenstans, varken som tillåtet eller förbjudet.
>
> **Mitt råd:** stäng hålet i samma PR. Vi lägger till "lättar på texten i en kärnregel" bland det som bara en majorversion får göra. Precis som för resten av den listan får en minorversion göra det före 1.0, om ändringsloggen säger det. Då är 0.18 tillåten, och efter 1.0 kan ingen lätta på en kärnregel i smyg. Jag skriver ner ditt svar som ett beslut.
>
> Svara **"ja"** så skriver jag beslutet och startar arbetaren.

Translation:

> **The question for you: may 0.18 loosen the text of a core rule?**
>
> `repo.version` says that a minor version adds or tightens rules. Only a major version may change the form, rename the key of a core rule, or add rules to the core and remove them. Before 1.0, a minor version may also do those things. Loosening the text of a core rule is stated nowhere, as neither allowed nor forbidden.
>
> **My advice:** close the gap in the same PR. We add "loosens the text of a core rule" to what only a major version may do. As with the rest of that list, a minor version may do it before 1.0, if the changelog says so. Then 0.18 is allowed, and after 1.0 nobody can loosen a core rule quietly. I write your answer down as a decision.
>
> Answer **"yes"** and I write the decision and start the worker.

## Answer

> ja

Translation: yes.

## What follows

- `repo.version`, `ratchet.si-version` and "What 1.0 promises" in SELF-IMPROVEMENT.md add loosening the text of a core rule to what only a major version does. Before 1.0, a minor version may do it too, and the changelog lists it.
- 0.18 loosens the text of `ratchet.protected-main`, as D-2026-11-29-sole-owner-bypass allows, and its changelog lists that.
- (P) No check sees whether a change to a core rule's text loosens it. The ratchet of `repo.version` says so.
