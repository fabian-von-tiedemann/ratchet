# D-2026-12-20-pause-pilot: the colleagues' pilot is paused, and the maintainer's own rollouts come first

- Date: 2026-12-20
- Decided by: Ratchet's maintainer
- Kind: decision (D)
- Replaces: none
- Amends: none
- Ends: none

## Question

The control room put this to the maintainer in Swedish on 2026-12-19, as the first of five choices:

> **1. Pausa piloten**
> - Utskicket till de två kollegorna gick 2026-12-04, och påminnelsen 2026-12-11. Inget svar har kommit.
> - Piloten står först i HANDOVER.md, så varje ny session börjar med den som nästa steg.
> - Piloten skulle visa vilka färdiga kontroller ett annat repo saknar. Kontroller byggs först när två av dem saknar samma sak.
> - Den hjälper också ett av villkoren för 1.0: att ett annat repo har följt en tagg i 30 dagar. Ditt eget nästa projekt räknas också där.
> - Jag skrev i går att #47 och #220 väntar på piloten. Det stämmer inte, för båda är stängda.
> - *Rekommendation:* pausa piloten. Jag flyttar ner den i HANDOVER och skriver varför, och den öppnas igen när svar kommer.

Translation:

> **1. Pause the pilot**
> - The outreach to the two colleagues went out on 2026-12-04, and the reminder on 2026-12-11. No answer has come.
> - The pilot stands first in HANDOVER.md, so every new session starts with it as the next step.
> - The pilot was to show which ready checks another repo lacks. Checks are built only when two of them lack the same one.
> - It also helps one of the criteria for 1.0: that another repo has followed a tag for 30 days. Your own next project counts there too.
> - I wrote yesterday that #47 and #220 wait on the pilot. That is not true, since both are closed.
> - *Recommendation:* pause the pilot. I move it down in HANDOVER and write why, and it opens again when answers come.

## Answer

The names of two repos are replaced by placeholders in brackets.

> du kan pausa piloten. om vi menar att vi ska få feedback av kollegor. jag rullar ut det på [repo 1] och i [repo 2]

Translation:

> you can pause the pilot. if we mean getting feedback from colleagues. I am rolling it out on [repo 1] and in [repo 2]

## What follows

- The colleagues' pilot is paused, and HANDOVER.md no longer puts it first. It is taken up again if the colleagues answer.
- First in the order of the work toward 1.0 is now what the maintainer's rollout of Ratchet in two other repos shows. Its friction and the ready checks it lacks come first, as the friction of #221 did ([D-2026-11-30-adopter-friction-first](D-2026-11-30-adopter-friction-first.md)), reported as issues with nothing that identifies the repos (`repo.nothing-identifying`).
- (P) The two rollouts can give the evidence for the two judged criteria of 1.0 in `SELF-IMPROVEMENT.md`: a real register that has gone through two upgrades, and another repo that has followed a tag for 30 days.
