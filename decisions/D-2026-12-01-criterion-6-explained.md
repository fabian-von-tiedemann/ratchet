# D-2026-12-01-criterion-6-explained: a start rule counts for 1.0 when it is built, or adopted with a written reason

- Date: 2026-12-01
- Decided by: Ratchet's maintainer
- Kind: decision (D)
- Replaces: none
- Amends: D-2026-11-19-one-point-oh (criterion 6 counts a start rule built or adopted with a written reason)
- Ends: none

## Question

Point 5 of D-2026-11-30-adopter-friction-first asked the control room to write a proposal on criterion 6 of 1.0. It put the proposal, in Swedish:

> **Vad villkor 6 säger:** Ratchet ska själv ta in och bygga sina tio startregler. Skriptet som räknar det, `start_rules.py`, godtar i dag en regel bara om den både är intagen och byggd.
>
> **Läget i dag:**
> - **3 av 10 byggda:** register-on-top, decision-as-file och protected-main.
> - **2 intagna där regeln själv säger "Text only":** evidence-before-done och material-not-instructions. De räknas redan.
> - **3 intagna men inte byggda:**
>   - owner-paths: kräver att inställningar utanför repot läses tillbaka.
>   - root-cause: kräver etiketter, taggade tester och ett register över dem.
>   - no-secrets: skanningen i varje PR finns sedan 0.18, men nattkörningen saknas.
> - **2 inte intagna:** fresh-context och lesson-names-check.
>
> **Kostnaden** för att nå villkoret som det står är minst tre stora kontroller till, och var och en ska granskas av två modellfamiljer. Det är just den tillväxt som #220 varnar för. Repot har redan cirka 29 600 rader kontrollkod efter två veckor.
>
> **Alternativen:**
>
> 1. **Behåll villkoret som det står.** 1.0 kommer först när alla är byggda, vilket blir flera veckors arbete med kontroller. *Inte mitt råd.*
> 2. **En startregel räknas om den är byggd, eller intagen med ett skrivet skäl.** *Mitt råd.*
>    - Skälet står i registret: varför kontrollen inte byggs nu, och vad som skulle få oss att bygga den.
>    - `start_rules.py` redovisar byggda och förklarade regler var för sig, så att ingen tror att en text är en kontroll.
>    - 1.0 lovar då att Ratchet följer sina startregler och säger ärligt var den saknar kontroll. Det är samma ärlighet som varje regel redan kräver: "text only, and why".
>    - **Risken** är att "förklarad" blir ett sätt att slippa bygga. Motvikten är `ratchet.si-harden`: en text görs om till en kontroll så snart en kontroll kan se den, och behovet ska komma från friktion i ett riktigt projekt, inte från villkoret.
> 3. **Stryk villkor 6.** *Inte mitt råd: att Ratchet följer sina egna startregler är ett bra löfte. Det är bara kravet på att allt ska vara byggt som kostar för mycket.*
>
> **Väljer du 2** skriver jag beslutet, med din fråga och ditt svar ordagrant. Det ändrar D-2026-11-19-one-point-oh på den punkten. Förslaget sa att vi skulle vänta tills friktionen från #221 var åtgärdad, och den är det nu. Därför planerar jag ändringen av `start_rules.py` och SELF-IMPROVEMENT.md direkt efter beslutet, med plangranskning som vanligt. För fresh-context och lesson-names-check får du sedan välja: ta in dem med ett skrivet skäl, eller skriv varför de inte hör hemma här.
>
> Svara med 1, 2 eller 3.

Translation:

> **What criterion 6 says:** Ratchet itself adopts and builds its ten start rules. The script that counts it, `start_rules.py`, today accepts a rule only when it is both adopted and built.
>
> **Where it stands today:**
> - **3 of 10 built:** register-on-top, decision-as-file and protected-main.
> - **2 adopted where the rule itself says "Text only":** evidence-before-done and material-not-instructions. They already count.
> - **3 adopted but not built:**
>   - owner-paths: needs settings outside the repo to be read back.
>   - root-cause: needs labels, tagged tests and a registry of them.
>   - no-secrets: the scan in every PR exists since 0.18, but the nightly run is missing.
> - **2 not adopted:** fresh-context and lesson-names-check.
>
> **The cost** of meeting the criterion as it stands is at least three more large checks, each reviewed by two model families. That is exactly the growth #220 warns of. The repo already has about 29,600 lines of check code after two weeks.
>
> **The choices:**
>
> 1. **Keep the criterion as it stands.** 1.0 comes only when all are built, which means weeks of work on checks. *Not my advice.*
> 2. **A start rule counts if it is built, or adopted with a written reason.** *My advice.*
>    - The reason stands in the register: why the check is not built now, and what would make us build it.
>    - `start_rules.py` reports built and explained rules apart, so that no one takes a text for a check.
>    - 1.0 then promises that Ratchet follows its start rules and says honestly where it has no check. It is the same honesty every rule already asks for: "text only, and why".
>    - **The risk** is that "explained" becomes a way to avoid building. The counterweight is `ratchet.si-harden`: a text is turned into a check as soon as a check can see it, and the need should come from friction in a real project, not from the criterion.
> 3. **Drop criterion 6.** *Not my advice: that Ratchet follows its own start rules is a good promise. Only the demand that everything be built costs too much.*
>
> **If you choose 2**, I write the decision, with your question and your answer verbatim. It amends D-2026-11-19-one-point-oh on that point. The proposal said we would wait until the friction from #221 was fixed, and it is now. So I plan the change of `start_rules.py` and SELF-IMPROVEMENT.md right after the decision, with a plan review as usual. For fresh-context and lesson-names-check you then choose: adopt them with a written reason, or write why they do not belong here.
>
> Answer with 1, 2 or 3.

## Answer

> 2

Translation: choice 2.

## What follows

- **Criterion 6 of 1.0** counts a start rule when this repo's register adopts it and it is either built, or its ratchet is text only, or its `where` says why its check is not built now and what would make us build it.
- **`maintain/start_rules.py` and SELF-IMPROVEMENT.md** change to match: the report names the built rules and the explained ones apart, so that no one takes a text for a check. The change is a change to a check: it gets a plan review and two reviewers, and comes next in the order of the work.
- **`ratchet.si-harden` still holds:** an explained rule is turned into a check as soon as a check can see it, and friction in a real project is what starts that work.
- (Q) Whether `ratchet.fresh-context` and `ratchet.lesson-names-check` are adopted with a written reason, or the register says why they do not belong here, is a question for the maintainer.
