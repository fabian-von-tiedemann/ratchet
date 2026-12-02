# D-2026-12-02-tripwire-and-first-red: skills run no shell commands as they load, the tripwire runs in Codex too, and the first red check of the map-only mode is a ready check gone red

- Date: 2026-12-02
- Decided by: Ratchet's maintainer
- Kind: decision (D)
- Replaces: none
- Amends: D-2026-11-26-field-comparison (the first red check of the map-only mode is a ready check gone red)
- Ends: none

## Question

Step 2 of the order of the work in HANDOVER.md held two questions for the maintainer: #170 together with #241, and what counts as the first red check in the map-only mode. The control room put them in Swedish. It is quoted whole, except for the last paragraph before the request for an answer. That paragraph asked for an approval of a pull request that changed HANDOVER.md, and it is left out here as the control room's own elision:

> Jag har läst bakgrunden. Här är frågorna i steg 2, var och en med mitt råd.
>
> **Fråga 1: snubbeltråden och skills (#170 och #241).** Snubbeltråden är kroken som stoppar riskabla kommandon, som en force push. Den har två luckor:
> - När en skill laddas kan den köra egna skalkommandon som kroken aldrig ser (#170).
> - Kroken körs bara i Claude Code, men Codex 0.173 kan nu också stoppa kommandon med en krok (#241).
>
> Valen:
> - **1a.** Stäng av att skills får köra kommandon när de laddas, med inställningen `disableSkillShellExecution: true` i repots inställningar för Claude Code. Det är ett lås, inte ett filter. Inga av de skills vi använder behöver det, eftersom superpowers inte kör några sådana kommandon. Snubbeltråden körs dessutom som krok i Codex. Båda delarna görs i en plan som granskas först. *Mitt råd.*
> - **1b.** Låt snubbeltråden granska även de kommandon skills kör. Det kräver Claude Code 2.1.332 eller senare, och minin har 2.1.326. Mer arbete för samma skydd.
> - **1c.** Vänta tills ett riktigt projekt har stött på problemet.
>
> Även med 1a blir regeln inte helt byggd, eftersom Gemini-granskaren fortfarande kör utan krok. Registret kommer att säga det.
>
> **Fråga 2: vad räknas som "första röda kontroll" i kartläggningsläget?** Ni har ett mål om högst tio minuter från kloning till första röda kontroll. Men i kartläggningsläget blir ingenting rött: `map.py` underkänner bara en felaktigt skriven karta, inte luckorna den hittar. Målet är alltså inte definierat.
> - **2a.** Den första röda kontrollen är en färdig kontroll ur Ratchet som körs i ens eget repo och slår larm på ett riktigt fel. Kartan visar till exempel en lucka för hemligheter. Då kör man `secret_scan.py`, och den blir röd på en planterad testnyckel. TRYING.md får ett femte steg som visar det. Tiden mäts vid nästa release. *Mitt råd, eftersom det ger användaren ett riktigt lås och inte bara en lista. Om `secret_scan.py` går att köra direkt i ett annat repo har jag inte provat än, så det blir första steget i planen.*
> - **2b.** Den första luckan som kartan visar räknas som rött. Det är enkelt, men ingen kontroll har slagit larm.
> - **2c.** Stryk tiominutersmålet för kartläggningsläget och behåll det bara för vanlig adoption med `init.py`.
>
> […]
>
> Svara till exempel **"ja på råd, ja #244 vid 23a717c"**. Då skriver jag ett beslut med dina svar ordagrant och planerar sedan arbetet, med plangranskning som vanligt.

Translation:

> I have read the background. Here are the questions of step 2, each with my advice.
>
> **Question 1: the tripwire and skills (#170 and #241).** The tripwire is the hook that stops risky commands, such as a force push. It has two gaps:
> - A skill can run shell commands of its own as it loads, which the hook never sees (#170).
> - The hook runs only in Claude Code, but Codex 0.173 can now also stop commands with a hook (#241).
>
> The choices:
> - **1a.** Turn off shell commands run by skills as they load, with the setting `disableSkillShellExecution: true` in the repo's settings for Claude Code. It is a lock, not a filter. None of the skills we use needs it, since superpowers runs no such commands. The tripwire also runs as a hook in Codex. Both parts are done in one plan that is reviewed first. *My advice.*
> - **1b.** Let the tripwire judge the commands that skills run too. It needs Claude Code 2.1.332 or later, and the machine has 2.1.326. More work for the same protection.
> - **1c.** Wait until a real project has met the problem.
>
> Even with 1a the rule is not fully built, since the Gemini reviewer still runs without a hook. The register will say so.
>
> **Question 2: what counts as the "first red check" in the map-only mode?** You have a goal of at most ten minutes from the clone to the first red check. But in the map-only mode nothing goes red: `map.py` fails only a map written wrongly, not the gaps it finds. So the goal is not defined.
> - **2a.** The first red check is a ready check from Ratchet that runs in your own repo and fails on a real fault. The map shows, for example, a gap for secrets. Then you run `secret_scan.py`, and it goes red on a seeded test key. TRYING.md gets a fifth step that shows it. The time is measured at the next release. *My advice, since it gives the user a real lock and not only a list. Whether `secret_scan.py` can be run directly in another repo I have not tried yet, so that is the first step of the plan.*
> - **2b.** The first gap the map shows counts as red. It is simple, but no check has failed.
> - **2c.** Drop the ten-minute goal for the map-only mode and keep it only for the usual adoption with `init.py`.
>
> […]
>
> Answer, for example, **"yes on the advice, yes #244 at 23a717c"**. I will then write a decision with your answers verbatim and plan the work, with a plan review as usual.

## Answer

> ja på råd, ja #244 vid 23a717c

Translation: yes on the advice, yes #244 at 23a717c. The second part is the approval of that pull request, which the control room submitted.

## What follows

- **1a.** This repo's settings for Claude Code turn off shell commands that a skill runs as it loads, and the tripwire runs as a blocking hook in Codex too. It is one plan, reviewed before it is built. The register's `where` for `ratchet.irreversible-waits` says which harnesses run the hook and which do not. The Gemini reviewer runs without it, so the check stays "text only for now".
- **2a.** In the map-only mode, the first red check is a ready check from Ratchet, such as `checks/secret_scan.py`, run in the adopter's own repo and failing on a seeded fault. TRYING.md shows it as a fifth step. The next release measures the time from the clone to that red check. The plan's first step tries whether `secret_scan.py` runs as it is in another repo.
- The order in HANDOVER.md takes the two plans in place of the questions.
