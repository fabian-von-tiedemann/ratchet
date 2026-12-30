# D-2026-12-30-new-terms: a new term that the owner or the users will meet is the owner's decision, and the check of the nightly run stays as it is

- Date: 2026-12-30
- Decided by: Ratchet's maintainer
- Kind: decision (D)
- Replaces: none
- Amends: D-2026-11-22-second-redraw (one more sentence in ratchet.ask-the-owner)
- Ends: none

## Question

`D-2026-12-29-after-ten-pull-requests` (choice 2) left the text of the sentence for #377 to its pull request. The control room put two choices to the maintainer on 2026-12-30, in Swedish:

> 1. **Låt kontrollen i #345 vara som den är.** Den kan larma i onödan om GitHub startar jobben mycket sent, som tre gånger i december innan nattsökningen fanns. Händer det igen föreslår jag en gräns på 28 timmar. Att bygga den nu kostar två granskningar och troligen en bypass av dig. **Rek: ja, låt den vara.**
>
> 2. **Texten om nya ord (#377), en mening till i `ratchet.ask-the-owner`:**
>    > A new term that the owner or the users will meet is the owner's decision, before it is built into names of files or data.
>
>    På svenska: ett nytt ord som ägaren eller användarna kommer att möta beslutar ägaren om, innan det byggs in i namn på filer eller data. Ingen kontroll kan se om agenten frågade, så regeln förblir "text only". **Rek: ja.** Då skriver jag PR:en, och du godkänner den som vanligt vid exakt head.

Translation:

> 1. **Leave the check in #345 as it is.** It can raise an alarm for nothing if GitHub starts the jobs very late, as three times in December before the nightly scan existed. If it happens again I propose a limit of 28 hours. Building it now costs two reviews and probably a bypass by you. **Recommendation: yes, leave it.**
>
> 2. **The text on new words (#377), one more sentence in `ratchet.ask-the-owner`:**
>    > A new term that the owner or the users will meet is the owner's decision, before it is built into names of files or data.
>
>    In Swedish: a new word that the owner or the users will meet is decided by the owner, before it is built into names of files or data. No check can see whether the agent asked, so the rule stays "text only". **Recommendation: yes.** Then I write the pull request, and you approve it as usual at the exact head.

## Answer

> Ja

Translation: yes, to both.

## What follows

- **Choice 1:** `maintain/nightly_run.py` does not change, and #345 stays open. A comment there holds the start times of the first week.
- **Choice 2:** `ratchet.ask-the-owner` gets the sentence, after the one on housekeeping and technical choices. It is a core rule, tightened, and no rule is added. It stays text only.
