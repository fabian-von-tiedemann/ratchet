# D-2026-12-06-review-brief-script: a script builds the review assignment

- Date: 2026-12-06
- Decided by: Ratchet's maintainer
- Kind: decision (D)
- Replaces: none
- Amends: D-2026-12-01-start-rules-adopted (the review script is built now, not after a review missed a fault)
- Ends: none

## Question

The maintainer answered twice in the control room's chat, both times in Swedish. The first question came after a video on agent skills, as three choices:

> 1. **Ska jag skriva en plan för ett skript som bygger granskningsuppdragen?** *Rekommendation: ja.* Skriptet tar roll, PR, head, ärende och riskklass och skriver uppdraget från en mall. Det är just det som saknas för att `ratchet.fresh-context` ska bli en byggd kontroll, och det sparar arbete varje gång. Det ändrar en kontroll, så Codex granskar planen först.
> 2. **Ska videon in i kunskapsrepot?** *Rekommendation: bara som en loggpost, utan egen anteckning.* Den är en sekundär översikt. Cherny-intervjun läggs till som källa till hållningen om att rensa inaktuell text.
> 3. **Ska vi pröva Chernys råd och köra morgonkollen en gång utan delar av instruktionerna?** *Rekommendation: inte nu.* Morgonkollens regler är främst spärrar, och dem behåller vi. Det passar bättre inför 1.0.

Translation:

> 1. **Shall I write a plan for a script that builds the review assignments?** *Recommendation: yes.* The script takes the role, the PR, the head, the issue and the risk class and writes the assignment from a template. That is just what is missing for `ratchet.fresh-context` to become a built check, and it saves work every time. It changes a check, so Codex reviews the plan first.
> 2. **Shall the video go into the knowledge repo?** *Recommendation: only as a log entry, without a note of its own.* It is a secondary overview. The Cherny interview is added as a source for the stance on clearing out stale text.
> 3. **Shall we try Cherny's advice and run the morning check once without parts of the instructions?** *Recommendation: not now.* The rules of the morning check are mainly guards, and we keep those. It fits better before 1.0.

The second question came after a reviewer from another model family had reviewed the plan:

> 1. **Ska skriptet för #281 byggas?** *Rekommendation: ja.* En Opus-arbetare bygger det enligt planen, och sedan granskar Codex och Gemini. Därefter skriver skriptet granskningsuppdragen i stället för att jag kopierar dem för hand. Svara "ja #281".

Translation:

> 1. **Shall the script for #281 be built?** *Recommendation: yes.* An Opus worker builds it according to the plan, and then Codex and Gemini review. After that, the script writes the review assignments instead of my copying them by hand. Answer "ja #281".

## Answer

To the first question:

> ja på råden

Translation: yes to the recommendations.

To the second question:

> ja på reks

Translation: yes to the recommendations.

## What follows

- The script is built: `maintain/review_brief.py` writes one review assignment for one pull request, head and reviewer from a template, and refuses a second one for the same three in the same directory (issue #281).
- `ratchet.fresh-context` stays "text only for now". Its `where` names the script and what it does not see. It moves to built only by a later decision, once the script has been used for every review for a while.
- D-2026-12-01-start-rules-adopted had the register say that a review missed because its assignment steered it would make us build the check. The maintainer chose to build it now.
- Choices 2 and 3 of the first question concern the control room's own notes and its morning check, not this repo.
