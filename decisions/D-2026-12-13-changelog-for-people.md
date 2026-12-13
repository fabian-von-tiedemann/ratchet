# D-2026-12-13-changelog-for-people: release 0.21, and the changelog follows Keep a Changelog and is written for people

- Date: 2026-12-13
- Decided by: Ratchet's maintainer
- Kind: decision (D)
- Replaces: none
- Amends: none
- Ends: none

## Question

The maintainer asked "ska vi lägga ut en ny version?" ("shall we put out a new version?"). The control room answered in Swedish on 2026-12-13:

> Ja, det tycker jag. 0.20 släpptes den 5 december, och sedan dess har 24 ändringar kommit in på main.
>
> - **Vad 0.21 innehåller:** sex experimentella regler som ändrats utifrån förslag från verklig användning, däribland det nya steget "att skicka något utanför projektet" och regeln att den som begär något inte får godkänna det själv. Dessutom har handböckerna rättats så att de stämmer med registret.
> - **Ingen formändring.** Därför räknas 0.21 som ännu en tagg mot första kriteriet för 1.0.
> - **Den som använder Ratchet** behöver bara klistra in de nya posterna som `upgrade.py` skriver ut.
>
> Släppet blir en egen PR. I den läser jag igenom changelog-posten igen som en användare skulle göra, och jag mäter stegen och minuterna för att komma igång i ett tomt repo och för att uppgradera från 0.20. Codex granskar med hög ansträngning. Sedan ber jag om ditt ja med PR och head, och taggningen sker automatiskt när PR:en slås ihop.
>
> **Råd:** ja, jag börjar nu. Svara "ja" så sätter jag igång.

Translation:

> Yes, I think so. 0.20 was released on December 5, and 24 changes have come into main since then.
>
> - **What 0.21 holds:** six experimental rules changed from proposals made in real use, among them the new step "sending something outside the project" and the rule that the one who requests something may not approve it themselves. The handbooks have also been fixed to agree with the register.
> - **No change of form.** So 0.21 counts as one more tag toward the first criterion of 1.0.
> - **A project that uses Ratchet** only needs to paste the new entries that `upgrade.py` prints.
>
> The release is a PR of its own. In it, I read the changelog entry once more as a user would, and I measure the steps and minutes to get started in an empty repo and to upgrade from 0.20. Codex reviews at high effort. Then I ask for your yes with the PR and head, and the tag is made automatically when the PR is merged.
>
> **Advice:** yes, I start now. Answer "yes" and I get going.

## Answer

> ja
>
> Och jag vill verkligen förbättra changelogen. Kan du se till att göra det? Så att det följer keep a changelog? Lätt för människor att läsa? Agenter kan läsa repot om de vill veta tänker jag

Translation:

> yes
>
> And I really want to improve the changelog. Can you see to it? So that it follows keep a changelog? Easy for people to read? Agents can read the repo if they want to know, I think

## What follows

- **0.21 is released** in a release pull request, merged on the maintainer's word on its head.
- **The changelog is written for people,** from 0.21 on, in the form of [Keep a Changelog](https://keepachangelog.com/en/1.1.0/): the changes of each version grouped under Added, Changed, Deprecated, Removed, Fixed and Security, in plain words. A change that only this repo's own checks, scripts and process see stays out of it; the pull requests and the repo hold that. `AGENTS.md`, "How to write the changelog", gives the form.
- **What stays, because a check or a rule reads it:** the heading `## MAJOR.MINOR (YYYY-MM-DD)`, which the release workflow reads, in place of Keep a Changelog's `## [MAJOR.MINOR] - YYYY-MM-DD`; the paragraph "In short", which `repo.short-pages` requires; the line "Changes of form:", which the form check of 1.0 reads; the record of `ratchet.si-measure`, which that rule puts in the changelog, now a short table with the method in the pull request; and the generated count, last.
- **Released entries stay as they were released.** `repo.version` and `maintain/released_text.py` keep each one as it stood at its tag.
- (P) Dropping the generated count from the changelog, or taking Keep a Changelog's heading, is a change to `maintain/`, with a plan review and two reviewers. It is not done here.
