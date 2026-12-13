# D-2026-12-13-six-old-proposals: five old proposals are closed, and identity numbers in the secret scan come after 1.0

- Date: 2026-12-13
- Decided by: Ratchet's maintainer
- Kind: decision (D)
- Replaces: none
- Amends: none
- Ends: none

## Question

The control room put the six oldest open proposals to the maintainer in Swedish on 2026-12-13:

> Jag har gått igenom de sex förslagen mot dagens kod och beslut. Mitt råd är att stänga fem av dem och behålla ett. Inget av dem krävs för 1.0.
>
> 1. **#17, ett andra säkerhetslager med en låst säkerhetsskill.** Beslutet 11-17 sa att det skulle vänta tills repot hade en hemlighetssökning, och den finns nu. Det skulle bli en ny experimentell regel, men taket är fullt med 17 av 17. Djupare granskning sker redan genom granskning efter risk. **Råd: stäng.**
> 2. **#61, personnummer i hemlighetssökningen.** Du sa ja i D-2026-11-29, men den är inte byggd än. Det blir en kontrolländring med planrunda och två granskare. Ratchets eget repo har inga personuppgifter, så nyttan ligger hos dem som använder Ratchet. **Råd: behåll, och ta den efter 1.0.**
> 3. **#73, kontroll att taket sänks när en regel flyttar in i kärnan.** Kärnan är fryst, och ingen flytt är planerad. Efter 1.0 kräver en flytt dessutom en ny huvudversion och ditt beslut, så du läser den ändå. **Råd: stäng. Den öppnas igen om en flytt kommer.**
> 4. **#74, kontroll att `since` inte ändras mellan släpp.** Den skyddar bara mot ett bokföringsfel. Ett släppt `ratchet.json` låses redan av en kontroll, och utrensningen är ändå ditt beslut. **Råd: stäng.**
> 5. **#181 del 2, `upgrade.py --apply`.** Del 1 och 3 är gjorda. Del 2 skulle skriva i projektets eget register, vilket kräver en stor kontrolländring med två granskare. **Råd: stäng. Den öppnas igen om piloten eller en verklig uppgradering visar fel som beror på inklistring.**
> 6. **#220, en budget för regelarbetet.** Den billigaste delen är redan med: släppen mäter tid i minuter. Resten skulle bli nya regler och kontroller, alltså just den tillväxt som #220 varnar för, och taket är fullt. **Råd: stäng, med den motiveringen.**
>
> Om du säger ja skriver jag ett beslut och tar bort #73 och #74 ur ordningen i HANDOVER.md. Det blir en PR som bara rör beslut och HANDOVER.md, så den behöver ingen granskning, men den väntar på ditt ja innan jag slår ihop den. Sedan stänger jag de fem ärendena med en kort kommentar var.
>
> Svara "ja" för allt, eller med nummer.

Translation:

> I have gone through the six proposals against today's code and decisions. My advice is to close five of them and keep one. None of them is needed for 1.0.
>
> 1. **#17, a second layer of security with a pinned security skill.** The decision of 11-17 said it would wait until the repo had a secret scan, and it has one now. It would be a new experimental rule, but the cap is full at 17 of 17. A deeper read already happens through review by risk. **Advice: close.**
> 2. **#61, identity numbers in the secret scan.** You said yes in D-2026-11-29, but it is not built yet. It is a change to a check, with a plan round and two reviewers. Ratchet's own repo holds no personal data, so the use lies with those who use Ratchet. **Advice: keep, and take it after 1.0.**
> 3. **#73, a check that the cap is lowered when a rule moves into the core.** The core is frozen, and no move is planned. After 1.0, a move also needs a new major version and your decision, so you read it anyway. **Advice: close. It is opened again if a move comes.**
> 4. **#74, a check that `since` does not change between releases.** It guards only against a mistake in bookkeeping. A released `ratchet.json` is already locked by a check, and the clean-out is your decision anyway. **Advice: close.**
> 5. **#181 part 2, `upgrade.py --apply`.** Parts 1 and 3 are done. Part 2 would write into the project's own register, which takes a large change to a check with two reviewers. **Advice: close. It is opened again if the pilot or a real upgrade shows faults from pasting.**
> 6. **#220, a budget for the work on rules.** The cheapest part is already in: the releases measure time in minutes. The rest would be new rules and checks, exactly the growth #220 warns against, and the cap is full. **Advice: close, with that reason.**
>
> If you say yes, I write a decision and take #73 and #74 out of the order in HANDOVER.md. It is a PR that touches only decisions and HANDOVER.md, so it needs no review, but it waits for your yes before I merge it. Then I close the five issues with a short comment each.
>
> Answer "yes" for all, or with numbers.

## Answer

> ja på alla råd

Translation: yes to all the advice.

## What follows

- #17, #73, #74, #181 and #220 are closed, each with a comment that names this decision. #73 is opened again if a rule is to move into the core, and #181 if the pilot or a real upgrade shows a fault from pasting.
- #61 stays open, and identity numbers in the secret scan come after 1.0. The nightly run of the secret scan keeps its place in the order in HANDOVER.md.
- (P) `SELF-IMPROVEMENT.md` and `maintain/README.md` still name #73 and #74 as the issue of a check not built. The sentences stay true of what is not checked, and the pointer is cut when either file is next changed.
