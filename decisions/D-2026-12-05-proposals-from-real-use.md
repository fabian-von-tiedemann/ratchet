# D-2026-12-05-proposals-from-real-use: four proposals from real use change four experimental rules, only listed kinds of finding block a merge, and #261 waits

- Date: 2026-12-05
- Decided by: Ratchet's maintainer
- Kind: decision (D)
- Replaces: none
- Amends: D-2026-11-19-review-by-risk (choice 3: listed kinds of finding block, and others become issues for later PRs)
- Ends: none

## Question

The control room put the five proposals #261 to #265 to the maintainer in Swedish, each with its advice. It is quoted whole, except for the end of the heading. That part named the project that filed the proposals, and it is left out here as the control room's own elision:

> ## De fem förslagen […]
>
> Förslagen kom in som #261–#265. De skickades från agentkontot med din tillåtelse. Jag läste igenom alla fem, och inga namn på personer eller företag finns i dem. Det står bara "a project".
>
> 1. **[#263](https://github.com/fabian-von-tiedemann/ratchet/issues/263): försök ta bort något innan du lägger till en kontroll.** När samma typ av fel kommer tillbaka ska man först fråga vad som kan tas bort, och lägga till en kontroll först efter det. Regeln blir bara text.
>    *Rekommendation: ja.* Lägg meningen i `ratchet.si-harden`, som är på prov, och inte i kärnan. Den stämmer med "en kortare sann text vinner".
> 2. **[#264](https://github.com/fabian-von-tiedemann/ratchet/issues/264): räkna fel som slank igenom granskningen.** Det blir ett femte tal i den mätning som görs varannan vecka.
>    *Rekommendation: ja.* Det kostar lite, och utan det talet går #265 inte att bedöma. Testet `test_budget.py` ändras, så PR:en behöver en granskning av planen och två granskare.
> 3. **[#265](https://github.com/fabian-von-tiedemann/ratchet/issues/265): bara fynd av vissa uppräknade slag stoppar en sammanslagning.** Förslaget lättar på en regel och står själv för det.
>    *Rekommendation: ja, beslutat tillsammans med #264.* Mina uppdrag till granskarna gör redan så ("Name a finding blocking only if …"), så förslaget skriver bara in hur vi redan arbetar. Det kopplar också till min analys av fynd som återkommer:
>    - Klass B, ett test som förblir grönt när skyddet tas bort, finns med på deras lista över fynd som stoppar.
>    - Klass A, en text som påstår mer än koden gör, finns inte med på listan. Den skulle jag lägga till.
> 4. **[#261](https://github.com/fabian-von-tiedemann/ratchet/issues/261): en rättelse får inte växa, och granskningsskriptet mäter hur mycket den växer.** Förslaget ändrar en kärnregel, `ratchet.two-rounds`. Siffrorna är starka: över 90 % av rättelserna gjorde PR:en större. Men förslaget säger själv att effekten av kontrollen inte är mätt än, och Ratchet har inget granskningsskript att mäta med.
>    *Rekommendation: vänta* tills de har mätt effekten i ungefär två veckor. Ta det sedan i samma beslut som #263.
> 5. **[#262](https://github.com/fabian-von-tiedemann/ratchet/issues/262): den första riktiga körningen får ett datum i arbetspaketet.** Det handlar om `ratchet.cr-workspace`, som är på prov. Förslaget lägger till två fält som ett schemalagt jobb kan läsa.
>    *Rekommendation: ja.* Det är litet och kan kontrolleras, och det tar tillbaka det som togs bort i 0.11 i en form som går att kontrollera.
>
> Säger du ja förbereder jag ett beslut som täcker de förslag du godkänner och låter en granskare läsa planen. Sedan blir det en PR per regel, med Codex och Gemini som granskare, eftersom `ratchet.json` ändras.

Translation:

> ## The five proposals […]
>
> The proposals came in as #261–#265. They were sent from the agents' account with your permission. I read all five, and no names of people or companies are in them. They only say "a project".
>
> 1. **#263: try to remove something before you add a check.** When the same kind of fault comes back, first ask what can be removed, and add a check only after that. The rule stays text only.
>    *Recommendation: yes.* Put the sentence in `ratchet.si-harden`, which is experimental, and not in the core. It agrees with "a shorter true text wins".
> 2. **#264: count faults that got past the review.** It becomes a fifth number in the measure made every two weeks.
>    *Recommendation: yes.* It costs little, and without that number #265 cannot be judged. The test `test_budget.py` changes, so the PR needs a review of the plan and two reviewers.
> 3. **#265: only findings of certain listed kinds stop a merge.** The proposal loosens a rule and says so itself.
>    *Recommendation: yes, decided together with #264.* My assignments to the reviewers already do this ("Name a finding blocking only if …"), so the proposal only writes down how we already work. It also ties in with my analysis of findings that recur:
>    - Class B, a test that stays green when the guard is removed, is on their list of findings that stop.
>    - Class A, a text that claims more than the code does, is not on the list. I would add it.
> 4. **#261: a fix must not grow, and the review script measures how much it grows.** The proposal changes a core rule, `ratchet.two-rounds`. The numbers are strong: over 90 % of the fixes made the PR larger. But the proposal itself says that the effect of the check is not measured yet, and Ratchet has no review script to measure with.
>    *Recommendation: wait* until they have measured the effect for about two weeks. Then take it in the same decision as #263.
> 5. **#262: the first real run gets a date in the work package.** It concerns `ratchet.cr-workspace`, which is experimental. The proposal adds two fields that a scheduled job can read.
>    *Recommendation: yes.* It is small and can be checked, and it brings back what was removed in 0.11 in a form that can be checked.
>
> If you say yes, I will prepare a decision that covers the proposals you approve and let a reviewer read the plan. Then there will be one PR per rule, with Codex and Gemini as reviewers, since `ratchet.json` changes.

## Answer

> ja

Translation: yes.

## What follows

- #263, #264, #265 and #262 change `ratchet.si-harden`, `ratchet.si-measure`, `ratchet.review-by-risk` and `ratchet.cr-workspace`, as `ratchet.json` has them in the pull request that carries this decision. #265 lists one more kind of finding that blocks: a text claims more than its code does.
- #261 waits until the project that filed it has measured the effect of its check, about 2026-12-19.
- Choice 3 of [D-2026-11-19-review-by-risk](D-2026-11-19-review-by-risk.md) is amended: the reviewer's own judgment of what blocks, and the fix in the next PR, become the listed kinds that block and an issue taken in a later PR.
- The control room took the four rules into one pull request, not one per rule, since a reviewer read the plan as one change.
