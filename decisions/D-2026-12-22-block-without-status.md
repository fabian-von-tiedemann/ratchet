# D-2026-12-22-block-without-status: the generated block leaves out where each check stands

- Date: 2026-12-22
- Decided by: Ratchet's maintainer
- Kind: decision (D)
- Replaces: none
- Amends: none
- Ends: none

## Question

An audit asked of each part of `AGENTS.md` whether every session needs it. The control room put this in the chat, in Swedish, as the first of its choices:

> **Ta bort statustabellen ur AGENTS.md** och länka till REGISTER.md. Alla projekt som använder det genererade blocket får också kortare text. Det ändrar kontrollkod, så det krävs plangranskning, två granskare och att du slår ihop förbi en röd kontroll. *Rek: ja, som nästa större ändring.*

Translation:

> **Take the status table out of AGENTS.md** and link to REGISTER.md. Every project that uses the generated block gets a shorter text too. It changes check code, so it needs a plan review, two reviewers, and you to merge it past a red check. *Recommendation: yes, as the next larger change.*

## Answer

> ok kör på rek

Translation: ok, go with the recommendation.

## What follows

- The block that `check_register.py` generates holds the rules, their translations and the rows by reference, and not the section "Where each check stands". `REGISTER.md` holds that section as before.
- (P) One line in the block names the keys that the register marks `text only for now`, so that a rule that names a check is not read as checked. The line points to `register.json`, since a register with rows by reference may have no `REGISTER.md`.
- No field of `register.json` or `ratchet.json` changes, and what a register may hold does not change. A project prints its block again when it upgrades, as before.
