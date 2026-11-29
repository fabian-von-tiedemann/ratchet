# D-2026-11-29-sole-owner-bypass: a sole owner may bypass the protection of main only when a pull request is merged

- Date: 2026-11-29
- Decided by: Ratchet's maintainer
- Kind: decision (D)
- Replaces: none
- Amends: D-2026-11-16-code-owner (the administrators' exemption holds only when a pull request is merged)
- Ends: none

Where the original names a private file, the name is replaced by a word in square brackets. Nothing else in the original is changed.

## Question

Issue #20 asks whether `ratchet.protected-main` may let administrators be exempt from the protection when a repo has a sole owner. The rule says the protection applies to administrators and agents too, and [D-2026-11-16-code-owner](D-2026-11-16-code-owner.md) exempts administrators in this repo. The exemption is used: a pull request that changes a workflow, or a check that the base cannot judge, makes the job `base` red on purpose, and the maintainer merges it as an administrator. The control room put a proposal with three options, in Swedish. Its first option, with the advice:

> 1. **Skärp regeln för en ensam ägare.** *(Mitt råd)*
>    - **Undantaget gäller bara PR:er.** En ensam ägare får gå förbi en röd kontroll, men bara när en PR slås ihop och aldrig med en direkt push. Det är GitHubs läge "pull requests only" för den som får gå förbi.
>    - **Skälet skrivs ner.** Varje sådan sammanslagning har skälet i PR:ens första rader, som vi redan gör.
>    - **Kontroll:** inställningen läses tillbaka med `gh api` av någon som har rätt att se den, och registret anger datumet.

Translation:

> 1. **Tighten the rule for a sole owner.** *(My advice)*
>    - **The exemption holds only for PRs.** A sole owner may bypass a red check, but only when a PR is merged and never with a direct push. That is GitHub's mode "pull requests only" for the one allowed to bypass.
>    - **The reason is written down.** Each such merge has the reason in the first lines of the PR, as we already do.
>    - **Check:** the setting is read back with `gh api` by someone allowed to see it, and the register gives the date.

The other options were to keep the rule and remove the exemption, so that a pull request that changes a workflow cannot be merged unless the protection is turned off for a while, or to leave the rule as "text only for now", so that criterion 6 of 1.0 cannot hold. The advice on both was no. The question in the chat, in Swedish:

> 2. **#20, om du som ensam ägare får gå förbi skyddet av main.** Förslaget ligger i `[privat anteckning]`. Mitt råd är alternativ 1: undantaget gäller bara PR:er, aldrig en direkt push. Kontrollera själv att undantaget i `skydd-main` står i läget "pull requests only". Jag kan inte se den inställningen.

Translation:

> 2. **#20, whether you as a sole owner may bypass the protection of main.** The proposal is in `[private note]`. My advice is option 1: the exemption holds only for PRs, never a direct push. Check yourself that the exemption in `skydd-main` is in the mode "pull requests only". I cannot see that setting.

## Answer

> ja på rek

Translation: yes to the recommendation.

## What follows

- The administrators' exemption of D-2026-11-16-code-owner holds only when a pull request is merged, never for a direct push to `main`, and each such merge gives its reason in the first lines of the pull request.
- The maintainer checks that the bypass in the ruleset `skydd-main` is in the mode "pull requests only". The agents' account cannot read that setting.
- (P) The rule text of `ratchet.protected-main` is changed so that a sole owner may bypass a red check only when a pull request is merged. This is a change to a core rule, which this decision allows (`repo.core-frozen`). Its plan is reviewed before it is built, and the register says "built" only once the setting has been read back and dated.
