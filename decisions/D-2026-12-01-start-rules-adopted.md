# D-2026-12-01-start-rules-adopted: this repo adopts ratchet.lesson-names-check and ratchet.fresh-context, each with a written reason

<!-- generated:status -->
Status: amended by D-2026-12-06-review-brief-script (the review script is built now, not after a review missed a fault)
<!-- /generated:status -->

- Date: 2026-12-01
- Decided by: Ratchet's maintainer
- Kind: decision (D)
- Replaces: none
- Amends: none
- Ends: none

## Question

The question that D-2026-12-01-criterion-6-explained left open, put by the control room, in Swedish:

> Under tiden behöver jag ditt svar på frågan i beslutet, eftersom den styr planen för `start_rules.py`. Två av startreglerna har Ratchet inte tagit in:
>
> **`ratchet.lesson-names-check`:** varje lärdom skrivs med en mall och säger vilken kontroll som ska fånga felet, eller "text only" och varför. Mallen är ett ärendeformulär där kontrollen är ett obligatoriskt fält. Ratchet har ingen sådan mall i dag.
>
> **`ratchet.fresh-context`:** granskaren startar i en ny tråd, med en modell från en annan familj, och uppdraget byggs av ett skript utan författarens beskrivning av vad som rättades. Ratchet gör det första hela tiden, med Codex och Gemini i nya trådar. Men på två punkter gör vi inte som regeln säger:
> - jag skriver uppdragen själv, inget skript bygger dem;
> - när jag ber om en ny granskning efter en rättelse beskriver jag själv vad som rättades.
>
> **Mina förslag:**
>
> 1. **lesson-names-check: ta in den och bygg den, eftersom det är billigt.** Det blir en ärendemall för lärdomar med kontrollen som obligatoriskt fält, och GitHub stoppar ett ärende där fältet saknas. Regeln står som "text only for now" tills vi har sett GitHub stoppa ett sådant ärende en gång. *Rekommenderas.*
> 2. **fresh-context: ta in den med ett skrivet skäl.** I registret står ärligt var vi avviker: inget skript bygger uppdraget, och uppdraget för en ny granskning beskriver rättelsen. Där står också vad som skulle få oss att bygga kontrollen, nämligen att en granskning missar något för att uppdraget styrde den. *Rekommenderas.*
> 3. **Eller: skriv att fresh-context inte hör hemma i Ratchets eget repo,** eftersom granskningarna körs i T3 och inte av ett skript i repot. *Inte mitt råd: vi följer regeln till största delen, så den hör hemma här.*
>
> Svara till exempel **"ja på dina råd"**, eller med siffror.

Translation:

> Meanwhile I need your answer to the question in the decision, since it steers the plan for `start_rules.py`. Ratchet has not adopted two of the start rules:
>
> **`ratchet.lesson-names-check`:** every lesson is written with a template and says which check is to catch the failure, or "text only" and why. The template is an issue form where the check is a required field. Ratchet has no such template today.
>
> **`ratchet.fresh-context`:** the reviewer starts in a new thread, with a model from another family, and the assignment is built by a script without the author's account of what was fixed. Ratchet does the first all the time, with Codex and Gemini in new threads. But on two points we do not do as the rule says:
> - I write the assignments myself, no script builds them;
> - when I ask for a new review after a fix, I describe what was fixed myself.
>
> **My proposals:**
>
> 1. **lesson-names-check: adopt it and build it, since it is cheap.** It becomes an issue template for lessons with the check as a required field, and GitHub stops an issue where the field is missing. The rule stands as "text only for now" until we have seen GitHub stop such an issue once. *Recommended.*
> 2. **fresh-context: adopt it with a written reason.** The register says honestly where we depart: no script builds the assignment, and the assignment for a new review describes the fix. It also says what would make us build the check, namely that a review misses something because the assignment steered it. *Recommended.*
> 3. **Or: write that fresh-context does not belong in Ratchet's own repo,** since the reviews run in T3 and not by a script in the repo. *Not my advice: we follow the rule for the most part, so it belongs here.*
>
> Answer for example **"yes to your advice"**, or with numbers.

The question was wrong on one point: this repo already has such a template, the issue form `.github/ISSUE_TEMPLATE/proposal.yml`, whose field Ratchet is required, though its fields are not the same as those of `templates/LESSON.md`.

## Answer

> ja på dina råd

Translation: yes to your advice, that is, choices 1 and 2.

## What follows

- **`ratchet.lesson-names-check`** is adopted, "text only for now". The issue form `.github/ISSUE_TEMPLATE/proposal.yml` is its template for lessons, and no new form is added. It becomes built when GitHub has been seen once to refuse an issue from the form without the field Ratchet, and that is recorded.
- **`ratchet.fresh-context`** is adopted, "text only for now". Its `where` says where this repo departs from the rule and what would make us build the check.
- Each start rule that names a check and is not built says in its `where` why it is not built now and what would make us build it, as D-2026-12-01-criterion-6-explained asks.
