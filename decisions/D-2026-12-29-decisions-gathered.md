# D-2026-12-29-decisions-gathered: fifteen decisions from December that stood only in issues or in the chat

<!-- generated:status -->
Status: amended by D-2026-12-29-after-ten-pull-requests (points 6, 7 and 9, on the skills table, #339 and the night agent)
<!-- /generated:status -->

- Date: 2026-12-29
- Decided by: Ratchet's maintainer
- Kind: decision (D)
- Replaces: none
- Amends: none
- Ends: none

## Question

The maintainer noticed on 2026-12-29 that `decisions/` had few new files. The control room had written some decisions in issues only, and some nowhere in this repo. It asked, in Swedish:

> **Ska jag samla dem i beslutsfiler?** Ja (Rek). Det blir en liten PR.

Translation: Shall I gather them in decision files? Yes (recommended). It becomes a small pull request.

They stand here in one file, each choice as the control room put it in the chat, in Swedish, with the date and a translation. Where a message held more than the choice, only the choice is quoted, and `[…]` marks a cut inside it. A link to an issue stands as its number, and the number of the choice in its message is left out. Each date is the day of the answer in UTC.

### 1. 2026-12-19

> **Låsta acceptanstester.** Jobbet `base` täcker det redan till stor del, så jag väntar med det tills ett fall visar att det behövs.

Translation:

> **Locked acceptance tests.** The job `base` covers it already for the most part, so I wait with it until a case shows that it is needed.

### 2. 2026-12-20

> **CONTROL-ROOM.md lämnas orörd.** Reglerna där är Ratchets regler för användare, inte instruktioner till agenterna här. De tas bort genom rensningen vid en release (`repo.subtract`). *Rek: lämna.*

Translation:

> **CONTROL-ROOM.md is left as it is.** The rules there are Ratchet's rules for users, not instructions to the agents here. They are removed by the clean-out at a release (`repo.subtract`). *Recommendation: leave it.*

### 3. 2026-12-21

> Den ursprungliga #261 i ratchet ("en rättelse får inte växa") ligger kvar och väntar på mätningen från projektet som skickade in den. *Rek: ja, tills du har siffrorna därifrån.*

Translation:

> The original #261 in ratchet ("a fix may not grow") stays open and waits for the measurement from the project that sent it in. *Recommendation: yes, until you have the figures from there.*

### 4. 2026-12-25

> Ska jag skriva i #339 att vi före bygget bestämmer vad ett försök ska visa, vad kroken får kosta och när den tas bort? *Rek: ja.*

Translation:

> Shall I write in #339 that before it is built we decide what a trial must show, what the hook may cost and when it is taken out? *Recommendation: yes.*

### 5. 2026-12-26

> Ska vi prova i ratchets egna PR:er från 0.22, som det andra projektet? Jag räknar bara dina ingrepp och väntan på granskare. Aktiva minuter står som okända, eftersom vi inte kan mäta dem. *Rek: ja, i tio PR:er, utan regeländring.*
>
> Ska jag svara i #356 med det, och skriva att en anteckning per PR får vänta tills de har mätt effekten? *Rek: ja.*

Translation:

> Shall we try it in ratchet's own pull requests from 0.22 on, like the other project? I count only your interventions and the wait for reviewers. Active minutes stand as unknown, since we cannot measure them. *Recommendation: yes, in ten pull requests, with no change of rule.*
>
> Shall I answer that in #356, and write that a note per pull request waits until they have measured the effect? *Recommendation: yes.*

### 6. 2026-12-27

> Ta bort den dagliga bevakningen av källorna? […] **Rek: ja** […]
>
> Ta bort skills-tabellen ur mallen för nya projekt? […] **Rek: ja.**
>
> Föra logg över tio ändringar i ett av dina projekt? Den visar vad reglerna fångade och hur många minuter det kostade dig. […] **Rek: ja.**

Translation:

> Remove the daily watch of the sources? […] **Recommendation: yes** […]
>
> Remove the table of skills from the template for new projects? […] **Recommendation: yes.**
>
> Keep a log of ten changes in one of your projects? It shows what the rules caught and how many minutes it cost you. […] **Recommendation: yes.**

### 7. 2026-12-27

> Bygga stoppet som kör testerna innan agenten får säga "klart" (#339)? Bedömningarna är oense, och vi har inget känt fall där det hade behövts. **Rek: nej**, inte förrän loggen visar ett.

Translation:

> Build the stop that runs the tests before the agent may say "done" (#339)? The assessments disagree, and we have no known case where it would have been needed. **Recommendation: no**, not until the log shows one.

### 8. 2026-12-27

> **#360:** låt regeln vara och håll ärendet öppet tills ett andra projekt gör samma sak, eller tills ett fel slinker igenom. **Rek: ja.**
>
> **#361:** låt projektet där det hände ha kontrollen som egen regel först. Fångar den något tar vi upp den till januariversionen eller senare. **Rek: ja.** […]

Translation:

> **#360:** leave the rule and keep the issue open until a second project does the same, or until a fault gets through. **Recommendation: yes.**
>
> **#361:** let the project where it happened have the check as a rule of its own first. If it catches something, we take it up for the January version or later. **Recommendation: yes.** […]

### 9. 2026-12-27

> **Nattagent:** en agent letar varje natt fel i det som slogs ihop under dagen, i ett av dina projekt. **Rek: ja, men först efter de tio ändringarna i projektloggen.** […]

Translation:

> **Night agent:** every night an agent looks for faults in what was merged during the day, in one of your projects. **Recommendation: yes, but only after the ten changes in the project's log.** […]

### 10. 2026-12-27

> **Avsluta #355 nu,** utan Geminis tolv granskningar. Då kan felen rättas direkt. Vi får inte veta om Gemini behövs som andra granskare, så den blir kvar. **Rek: ja.** Jag skriver i ärendet att vi bröt i förtid.

Translation:

> **End #355 now,** without Gemini's twelve reviews. Then the faults can be fixed at once. We do not learn whether Gemini is needed as the second reviewer, so it stays. **Recommendation: yes.** I write in the issue that we stopped early.

### 11. 2026-12-28

> **Ska projekt gå igenom sina instruktionsfiler vid varje ny modell?** […] Jag öppnar ett ärende om att skärpa en befintlig regel, och du godkänner texten i dess PR. **Rek: ja.**
>
> **Ska projekten också få en kort granskningsmall?** […] Ratchets egen mall kommer först. **Rek: ja, efter den.**

Translation:

> **Shall projects go through their instruction files at each new model?** […] I open an issue on tightening a rule that stands, and you approve the text in its pull request. **Recommendation: yes.**
>
> **Shall the projects get a short review template too?** […] Ratchet's own template comes first. **Recommendation: yes, after it.**

### 12. 2026-12-28

> **Lägga till frågan "vem har sagt den här regeln?" i #369.** **Rek: ja.**
>
> **Öppna ett ärende om att dina instruktioner förs vidare med dina egna ord, vad de gäller och när de slutar gälla.** **Rek: ja.**

Translation:

> **Add the question "who said this rule?" to #369.** **Recommendation: yes.**
>
> **Open an issue on passing your instructions on in your own words, with what they cover and when they stop.** **Recommendation: yes.**

### 13. 2026-12-28

> **Ska jag börja motivera varje nytt test redan i planen?** Då skriver jag vilket fel testet fångar som inget annat redan fångar. Finns inget sådant fel byggs inte testet.
> 1. **Ja (Rek).** Jag prövar det på de tio PR:er som ändå följs upp i #370. Det blir ingen ny regel.
> 2. **Nej,** vi fortsätter som nu.

Translation:

> **Shall I start giving the reason for each new test already in the plan?** Then I write which fault the test catches that nothing else already catches. If there is no such fault, the test is not built.
> 1. **Yes (recommended).** I try it on the ten pull requests that are followed up in #370 anyway. It becomes no new rule.
> 2. **No,** we go on as now.

### 14. 2026-12-29

> **0.24: tidigast den 25 januari (Rek).** […] **1.0: när Ratchet har visat sig hålla i riktiga projekt.** […] **Ska vi göra så?** Ja (Rek). […]

Translation:

> **0.24: on January 25 at the earliest (recommended).** […] **1.0: when Ratchet has proven to hold in real projects.** […] **Shall we do so?** Yes (recommended). […]

### 15. 2026-12-29

> **Ska jag lägga in det som ett förslag i Ratchet, utan namn på projektet?**
> - **Ja (Rek).** Själva regeln beslutar du om först när projektets tio PR:er är klara.
> - **Nej.** […]

Translation:

> **Shall I enter it as a proposal in Ratchet, without the project's name?**
> - **Yes (recommended).** You decide on the rule itself only when the project's ten pull requests are done.
> - **No.** […]

## Answer

> ja, samla dem i beslutsfiler

Translation: yes, gather them in decision files.

The answer to each point, as it was given on its day:

1. 2026-12-19:

   > ok kör på råd!

   Translation: ok, go with the advice!

2. 2026-12-20:

   > ok kör på rek för auditen

   Translation: ok, go with the recommendations for the audit

3. 2026-12-21:

   > ok kör på rek

   Translation: ok, go with the recommendation

4. 2026-12-25:

   > ok kör på rek

   Translation: ok, go with the recommendation

5. 2026-12-26:

   > ok kör på rek

   Translation: ok, go with the recommendation

6. 2026-12-27:

   > jag vill fortsätta bevaka insikter om att bygga agentfabriker. maximal automatisering.
   > låt skillsen vara kvar. om jag faktiskt använder dem och de hjälper. ,åste mäta. trodde inte jag använde skills, men om jag gör det så vill jag veta först innan jag tar bort
   > ja på övriga: […]

   Translation: I want to keep watching insights on building agent factories. maximal automation. / let the skills stay. if I actually use them and they help. must measure. I did not think I used skills, but if I do I want to know first before I remove them / yes to the rest: […]

7. 2026-12-27:

   > ja på övriga: […]

   Translation: yes to the rest: […]

8. 2026-12-27:

   > kör på rek

   Translation: go with the recommendation

9. 2026-12-27:

   > ok kör på rek

   Translation: ok, go with the recommendation

10. 2026-12-27:

   > kör på rek

   Translation: go with the recommendation

11. 2026-12-28:

   > kör på rek

   Translation: go with the recommendation

12. 2026-12-28:

   > kör på rek

   Translation: go with the recommendation

13. 2026-12-28:

   > kör på rek

   Translation: go with the recommendation

14. 2026-12-29:

   > ingen stress med 1.0 egentligen känner jag. […]

   Translation: no hurry with 1.0 really, I feel. […]

15. 2026-12-29:

   > ja på rek

   Translation: yes to the recommendation

## What follows

What each point settles:

1. No locked acceptance tests until a case shows the need.
2. The audit of instruction lines leaves `CONTROL-ROOM.md` alone.
3. #261 waits for the project's figures.
4. The terms of a trial of the stop hook are fixed before the hook is built. See also point 7.
5. Ten pull requests from 0.22 on are measured in the trial of #356. No rule changes before its result is read.
6. The daily watch of the sources stays, against the recommendation. The table of skills in the template stays until their use is measured, against the recommendation. A log of ten changes is kept in a project.
7. The hook of #339 is not built until a project records a "done" that was not true and that the hook would have stopped.
8. No rule changes for #360 or #361. Their comments say what would take each up.
9. The night agent waits for the log of point 6.
10. Check code keeps its two reviewers, with no evidence from the trial for or against the second.
11. #369 and #370. The text of each is decided with its pull request.
12. #369 has a fourth question. #372 is open, and no rule changes until a case is recorded.
13. A trial on the ten pull requests recorded in #370.
14. 1.0 has no date. The plan to hold a project on an older version for the sake of the criteria is not taken, and a date for 0.24 was not answered.
15. #377, on a new term that the owner or the users will meet. Whether a rule changes is decided later.

Choices from the same days that are carried out stand in their pull requests and are not repeated here: the order of work in December, the lines cut from `AGENTS.md` (#333, #342), the nightly secret scan (#343), the release of 0.22 (#357), the terms of the trial in #355 and how `init.py` reads the git config (#365).

(P) A decision that is made from now on gets its file in the pull request that carries it out, or in one of its own when nothing is built.
