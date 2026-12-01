# D-2026-12-01-landing-page-concept: the landing page is short, shows the values in short form and links to the principles

- Date: 2026-12-01
- Decided by: Ratchet's maintainer
- Kind: decision (D)
- Replaces: none
- Amends: D-2026-11-24-landing-page-pass (the page lists no principles, shows the values in short form, and fixes no headings); D-2026-11-25-prompt-per-tool (the word cap of the page is 700, not 1100)
- Ends: none

## Question

The first round of the pull request that adds this file, #233, rebuilt the landing page around what Ratchet is for and could not make it shorter: most of its words were blocks that `checks/test_pages.py` and `maintain/generate.py` require word for word. The control room put this to the maintainer on 2026-12-01, in Swedish, in two messages. The first:

> **Det här är fel regler, eller regler i vägen för det du vill nu:**
> - **Ordtaket.** Det har bara höjts, 400 → 780 → 1 100, ett steg per designpass. Ett tak som höjs varje gång skyddar ingenting.
> - **Exakt en `h1` och fyra `h2`.** Det är ren stil och låser sidans struktur.
> - **Värderingarna och alla elva principer måste stå på sidan i sin helhet.** Det är den största enskilda tyngden när sidan ska zooma ut.
> - **En motsägelse.** Testets egen beskrivning säger att principerna är "en länk, inte en lista". Det gällde före `D-2026-11-24`, så texten är fel i dag.
>
> Mina förslag:
>
> 1. **Ordtaket:** sänk det till ungefär den nya sidans längd efter passet, i stället för att höja det. *Rekommenderas.*
> 2. **Rubrikerna:** ta bort kravet på exakt fyra `h2`. Behåll en `h1` och att ingen rubriknivå hoppas över. *Rekommenderas.*
> 3. **Värderingar och principer:** de får visas i kort form eller som länk till RATCHET.md. Där de visas står de ordagrant. Det ändrar punkten i `D-2026-11-24` om att alla titlar ska listas. *Rekommenderas: det är det som gör att sidan kan zooma ut.*
> 4. **Ingen länk ut ur repot:** behåll den, så att inget kan spåra besökaren eller sluta fungera. *Rekommenderas: behåll.*
> 5. **Rätta motsägelsen** i testets beskrivning, oavsett vad du svarar på 3. *Rekommenderas.*

Translation:

> **These are the wrong rules, or rules in the way of what you want now:**
> - **The word cap.** It has only been raised, 400 → 780 → 1,100, one step for each design pass. A cap that is raised every time protects nothing.
> - **Exactly one `h1` and four `h2`.** That is pure style, and it locks the structure of the page.
> - **The values and all eleven principles must stand on the page in full.** That is the largest single weight when the page is to zoom out.
> - **A contradiction.** The test's own description says that the principles are "a link, not a list". That held before `D-2026-11-24`, so the text is wrong today.
>
> My proposals:
>
> 1. **The word cap:** lower it to about the length of the new page after the pass, instead of raising it. *Recommended.*
> 2. **The headings:** remove the requirement of exactly four `h2`. Keep one `h1` and that no heading level is skipped. *Recommended.*
> 3. **Values and principles:** they may be shown in short form or as a link to RATCHET.md. Where they are shown, they stand word for word. This changes the point in `D-2026-11-24` that all the titles are to be listed. *Recommended: it is what lets the page zoom out.*
> 4. **No link out of the repo:** keep it, so that nothing can track the visitor or stop working. *Recommended: keep.*
> 5. **Correct the contradiction** in the test's description, whatever you answer on 3. *Recommended.*

The second, after the release of 0.18:

> Landningssidan i [#233](https://github.com/fabian-von-tiedemann/ratchet/pull/233) väntar fortfarande på ditt val:
> 1. Ja på mina fem råd om sajtens regler, och en andra runda som kortar sidan på riktigt. *Rekommenderas.*
> 2. Ta #233 som den är nu, och korta senare.
> 3. Något annat.

Translation:

> The landing page in [#233](https://github.com/fabian-von-tiedemann/ratchet/pull/233) is still waiting for your choice:
> 1. Yes to my five pieces of advice on the rules of the site, and a second round that shortens the page for real. *Recommended.*
> 2. Take #233 as it is now, and shorten later.
> 3. Something else.

## Answer

> Ja

Translation: yes.

## What follows

Decided by the answer, on the rules of the page that `checks/test_pages.py` and `maintain/generate.py` hold:

- **The word cap follows the page down.** The test holds the page to under 700 words outside its CSS, where it held it to under 1100: the next multiple of 50 over the page as it was built short, at 687 words.
- **The headings have a structure and no fixed list:** exactly one `h1`, at least one `h2`, and no level skipped.
- **The values stand in short form:** the line that leads to them and the four values, word for word as `values.json` holds them, and right after them a link to where they stand in full, `RATCHET.md`. The story and the line that weighs them stand in `README.md` and `RATCHET.md`, and not on the page.
- **The principles are one link,** to `RATCHET.md#the-principles`, with their number from `ratchet.json`. The page lists none, and `generate.py` refuses a line that holds the id of the list it once held. For the page this returns to [D-2026-11-23-values-and-principles](D-2026-11-23-values-and-principles.md). The figure keeps one tooth for each principle, checked on its own.
- **Nothing links out of the repo,** as before.
- **The description of the test says what the test checks.**

Proposals (P) until the pull request is merged:

- The page tells one story, in this order: who it is for, an instruction against a check, and the one button; the problem; what you get; where it fits beside skills; how to start; the values and the wheel; who is behind it.
- The page no longer says that Ratchet ships no scanner, since `checks/secret_scan.py` is one. The test still fails a page that says so while `ratchet.no-secrets` has a reference check.
- No text of `values.json` changes.
