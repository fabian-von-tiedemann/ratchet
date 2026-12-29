# D-2026-12-29-after-ten-pull-requests: what a project's log of ten pull requests settles in Ratchet

- Date: 2026-12-29
- Decided by: Ratchet's maintainer
- Kind: decision (D)
- Replaces: none
- Amends: D-2026-12-29-decisions-gathered (points 6, 7 and 9, on the skills table, #339 and the night agent)
- Ends: none

## Question

A project that uses Ratchet had logged ten merged pull requests in a row: what the rules caught, the rounds of review, and whether the owner had read the change. The control room put five choices to the maintainer, in Swedish:

> 1. **"Ägaren ska ha läst" ändras till något som stämmer.** Du läste en av tio, och här i Ratchet säger du också ja på min sammanfattning. Förslag: agenten sammanfattar ändringen i chatten, granskaren kontrollerar att sammanfattningen är sann, och ditt ja gäller den versionen. Nackdelen är att ingen människa läser själva kontrollkoden. **Rek: ja, som förslag nu.** Texten beslutar du när projektet har provat det.
> 2. **Nya ord är ägarens beslut (#377).** Du hittade det som ingen granskning såg. **Rek: ja, en mening till i regeln, i 0.24.**
> 3. **Ta bort skills-tabellen ur mallen för nya projekt.** Ingen skill laddades i de sessioner som gick att räkna. Du ville mäta först, och nu är det mätt i ett projekt. **Rek: ja, i 0.24.**
> 4. **Lägg ner stoppkroken (#339).** Vi väntade på ett fall där den hade hjälpt. Så vitt jag kan se i tabellen hade den inte stoppat något av de åtta. Felen låg i innehållet, och i ett fall var alla prov gröna trots felet. **Rek: ja, stäng.**
> 5. **Nattlig felsökning: prova en gång först.** Bara ett fel har hittats efter godkänd granskning, men ingen har letat. Låt en agent leta en gång i de tio PR:erna. Hittar den något värt att rätta bygger vi den nattliga. **Rek: ja.**

Translation:

> 1. **"The owner has read it" changes to something that is true.** You read one of ten, and here in Ratchet too you say yes to my summary. Proposal: the agent sums up the change in the chat, the reviewer checks that the summary is true, and your yes covers that version. The drawback is that no person reads the code of the checks itself. **Recommendation: yes, as a proposal now.** You decide the text when the project has tried it.
> 2. **New words are the owner's decision (#377).** You found what no review saw. **Recommendation: yes, one more sentence in the rule, in 0.24.**
> 3. **Take the table of skills out of the template for new projects.** No skill was loaded in the sessions that could be counted. You wanted to measure first, and now it is measured in one project. **Recommendation: yes, in 0.24.**
> 4. **Drop the stop hook (#339).** We were waiting for a case where it would have helped. As far as I can see in the table, it would not have stopped any of the eight. The faults were in the content, and in one case every test was green despite the fault. **Recommendation: yes, close it.**
> 5. **Nightly fault search: try it once first.** Only one fault has been found after an approved review, but nobody has looked. Let an agent look once in the ten pull requests. If it finds something worth fixing, we build the nightly one. **Recommendation: yes.**

## Answer

> kör på rek

Translation: go with the recommendations.

## What follows

- **Correction of the figures.** The project had its log reviewed and corrected after the answer. The owner had read a decision file in one of the ten, not the whole pull request. The claims of "done" that were not true stand in eight of the ten, partly in other ones than the first version said. As the log describes them, the hook would have stopped none of them either. No choice changes.
- **Choice 1,** #384: a proposal. `ratchet.owner-paths` stands as it is until the maintainer decides its text.
- **Choice 2,** #377: one sentence in `ratchet.ask-the-owner`. The text is decided with its pull request.
- **Choice 3,** #385: the table leaves the template. `ratchet.skills-pinned` and `RECIPE.md` stay.
- **Choice 4:** #339 is closed.
- **Choice 5:** one search runs in the project, read only, with its terms fixed before it started: at least one fault worth fixing, and a nightly search is proposed; none, and it is not.
