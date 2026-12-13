# D-2026-12-12-outside-and-own-approval: sending something outside the project cannot be undone, and an approval that needs two people has a test that the requester cannot approve their own request

- Date: 2026-12-12
- Decided by: Ratchet's maintainer
- Kind: decision (D)
- Replaces: none
- Amends: none
- Ends: none

## Question

The control room put the three issues #303 to #305 to the maintainer in Swedish on 2026-12-11, and again, shorter, on 2026-12-12. The answer came to the second. Both are quoted, the first only for its items 2 and 3, which carry the advice in full:

> 2. **[#304](https://github.com/fabian-von-tiedemann/ratchet/issues/304) gäller riktiga data som skickas till en extern tjänst för att ägaren bad om det.** Det är samma förslag som [#47](https://github.com/fabian-von-tiedemann/ratchet/issues/47), men nu finns en verklig händelse bakom.
>    **Råd:** ja, men genom #47. Att skicka något utanför projektet blir ett av stegen som inte går att ångra i `ratchet.irreversible-waits`, som är på prov. Kärnregeln `no-secrets` säger redan att testdata ska vara syntetiska, så den ändras inte. Den föreslagna hooken bygger vi inte, eftersom den bara skulle gissa vilken sorts data som skickas. Jag stänger #304 som dubblett av #47.
>
> 3. **[#305](https://github.com/fabian-von-tiedemann/ratchet/issues/305) gäller att den som begär något inte ska kunna godkänna det själv.**
>    **Råd:** ja. Det blir en mening i `ratchet.boundaries-have-tests`, som är på prov: ett godkännande som kräver två personer har ett test där den som begärt något försöker godkänna sin egen begäran och nekas.
>
> Om du säger ja till 2 och 3 skriver jag ett gemensamt beslut för dem. Sedan blir det en PR per regel, granskad av Codex och Gemini eftersom `ratchet.json` ändras. Jag tar dem efter måndagens två PR:er.

> Hej! Bara en sak väntar på dig: ärendena #303–#305 som kom in i går.
>
> 1. **#303, flera utvecklare:** 1.0 gäller en ägare. Jag skriver det i TRYING.md, och teamreglerna får vänta tills ett andra team rapporterar samma sak.
> 2. **#304, riktiga data som skickas till en extern tjänst:** jag tar det genom #47, så att det blir ett av stegen som inte går att ångra i `irreversible-waits`. Sedan stänger jag #304.
> 3. **#305, ingen ska kunna godkänna sin egen begäran:** det blir en mening i `boundaries-have-tests`.
>
> Om du svarar "ja på råden" gäller det alla tre, och jag tar dem efter måndagens två PR:er.
>
> Jag har också en fråga: var #303 kollegornas pilot, eller ditt eget repo?

Translation:

> 2. **#304 is about real data sent to an outside service because the owner asked.** It is the same proposal as #47, but now there is a real incident behind it.
>    **Advice:** yes, but through #47. Sending something outside the project becomes one of the steps that cannot be undone in `ratchet.irreversible-waits`, which is experimental. The core rule `no-secrets` already says test data is synthetic, so it does not change. We do not build the proposed hook, since it would only guess what kind of data is sent. I close #304 as a duplicate of #47.
>
> 3. **#305 is about the requester not being able to approve their own request.**
>    **Advice:** yes. It becomes one sentence in `ratchet.boundaries-have-tests`, which is experimental: an approval that needs two people has a test in which the requester tries to approve their own request and is refused.
>
> If you say yes to 2 and 3, I write one decision for both. Then there is one PR per rule, reviewed by Codex and Gemini since `ratchet.json` changes. I take them after Monday's two PRs.

> Hi! Only one thing waits for you: the issues #303–#305 that came in yesterday.
>
> 1. **#303, several developers:** 1.0 is for one owner. I write that in TRYING.md, and the team rules wait until a second team reports the same thing.
> 2. **#304, real data sent to an outside service:** I take it through #47, so that it becomes one of the steps that cannot be undone in `irreversible-waits`. Then I close #304.
> 3. **#305, no one may approve their own request:** it becomes one sentence in `boundaries-have-tests`.
>
> If you answer "ja på råden" it holds for all three, and I take them after Monday's two PRs.
>
> I also have a question: was #303 the colleagues' pilot, or your own repo?

## Answer

> ja på råden

Translation: yes to the advice.

## What follows

- Item 1 is carried by [#307](https://github.com/fabian-von-tiedemann/ratchet/pull/307), which adds the sentence to `TRYING.md`. The question on #303 was left unanswered and does not change it.
- `ratchet.irreversible-waits` names a sixth step, sending something outside the project, and `ratchet.boundaries-have-tests` gains the test of an approval that needs two people, as `ratchet.json` has them in the pull request that carries this decision. No hook is built, and `ratchet.no-secrets` is unchanged.
- The line between inside and outside the project, posts in its own repos and the reviews the owner has set up being inside, and a deploy named among the sends, came from the review of the plan, not from the maintainer's words. It is a proposal (P) until the pull request is merged.
- The control room took the two rules into one pull request, not one per rule, since one plan review covered both.
