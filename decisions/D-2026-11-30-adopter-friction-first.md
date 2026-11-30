# D-2026-11-30-adopter-friction-first: an adopter's friction comes before new checks, and the cost of governance is measured in minutes

- Date: 2026-11-30
- Decided by: Ratchet's maintainer
- Kind: decision (D)
- Replaces: none
- Amends: D-2026-11-26-road-to-1-0 (the friction of #221 comes before any new check)
- Ends: none

## Question

Two issues came from the first try of Ratchet in a production app repo, filed through the agents' account:
- #221, a report of the try at 0.17;
- #220, a proposal that the work on rules and checks needs a budget.

The control room summed them up. The example map in TRYING.md on main states `"ratchet": "0.18"`, while README clones v0.17. A test added in #213 holds that example to `ratchet.json`, not to the released tag. Then it put five choices, in Swedish:

> 1. **Rätta versionsfelet i TRYING.md nu.** Exemplet binds till taggen som README klonar. Det är ett litet testbyte, men en kontroll ändras, så det behövs en kort plangranskning och sedan Codex och Gemini. *Mitt råd: ja, först av allt.*
> 2. **Rätta de falska larmen i `inventory.py`.** Det blir en egen PR efter punkt 1. *Mitt råd: ja.*
> 3. **Kartan får ett tredje läge, "in part", och ett sätt att visa det som hålls utanför repot.** Kartan ingår inte i formen för `ratchet.json` eller `register.json`, så tidsgränsen för 1.0 påverkas inte. *Mitt råd: ja, efter 1 och 2.*
> 4. **Om #220:** ta in den billigaste delen nu. Släppen mäter kostnad i minuter för agent och ägare, och vi pausar själva. När PR 1 av hemlighetssökningen är klar bygger vi inga nya kontroller förrän friktionen från #221 är åtgärdad. Taket och kravet på skäl i registret tar vi som förslag till experimentella regler, och du bedömer dem senare. *Mitt råd: ja.*
> 5. **Pröva om villkor 6 ska ändras.** Låt en startregel räknas om den antingen är byggd eller tagen in med ett skrivet skäl till att den bara är text. Det kräver ett beslut av dig. *Mitt råd: ja, jag skriver ett förslag så att du kan väga det.*
>
> Svara med siffror, eller "ja" för alla.

Translation:

> 1. **Fix the version fault in TRYING.md now.** The example is held to the tag that README clones. It is a small change of a test, but a check changes, so it needs a short plan review and then Codex and Gemini. *My advice: yes, first of all.*
> 2. **Fix the false alarms in `inventory.py`.** It becomes a PR of its own after point 1. *My advice: yes.*
> 3. **The map gets a third status, "in part", and a way to show what is held outside the repo.** The map is not part of the form of `ratchet.json` or `register.json`, so the clock for 1.0 is not affected. *My advice: yes, after 1 and 2.*
> 4. **On #220:** take in the cheapest part now. Releases measure cost in minutes of the agent and the owner, and we pause ourselves. When PR 1 of the secret scan is done, we build no new checks until the friction from #221 is fixed. The cap and the reason required for each row of the register we take as proposals for experimental rules, and you judge them later. *My advice: yes.*
> 5. **Consider whether criterion 6 should change.** Let a start rule count if it is either built or adopted with a written reason why it is only text. It needs a decision by you. *My advice: yes, I write a proposal so that you can weigh it.*
>
> Answer with numbers, or "yes" for all.

## Answer

> ja

Translation: yes.

## What follows

- **The order of the work toward 1.0.** The secret scan's first pull request is finished, since it is being built now. Then come the fixes for #221, in this order: the version in TRYING.md, the false missing paths of `inventory.py`, and the map's status "in part" with a way to show a rule held outside the repo. No new check is started before these are merged. The order in HANDOVER.md says this.
- **The cost of governance.** From the next release, the si-measure record also gives the minutes that the agent and the owner spent, not only script steps and seconds.
- (P) A cap on the share of pull requests that only change governance paths, and a reason required for each row of a register, are proposals for experimental rules. They are put to the maintainer later, with #220.
- (P) Whether criterion 6 of 1.0 should count a start rule adopted with a written reason why it is text only is a proposal the control room writes for the maintainer. It is not decided here.
