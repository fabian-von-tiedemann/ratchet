# D-2026-12-27-no-pass-by-weakening: an agent never gets a pass by weakening what judges its work

- Date: 2026-12-27
- Decided by: Ratchet's maintainer
- Kind: decision (D)
- Replaces: none
- Amends: none
- Ends: none

## Question

The control room put this in the chat on 2026-12-27, in Swedish, as the first of two choices:

> **Regel:** en agent får inte försvaga ett test, en kontroll eller ett krav för att bli godkänd, om du inte har bett om det. **Rek: ja**, som förslag till januariversionen.

The maintainer then asked whether things should not be released sooner, and the control room put this as the first of three choices:

> **Släpp 0.23 så snart den är granskad,** i stället för att vänta till mitten av januari. Den får felen ovan rättade och regeln om försvagade tester (#362). **Rek: ja.** Du godkänner varje PR och själva releasen.

Translation:

> **Rule:** an agent may not weaken a test, a check or a requirement to get a pass, unless you have asked for it. **Recommendation: yes**, as a proposal for the January version.

> **Release 0.23 as soon as it is reviewed,** instead of waiting until mid-January. It gets the faults above fixed and the rule on weakened tests (#362). **Recommendation: yes.** You approve each pull request and the release itself.

## Answer

To the first:

> ok kör på rek

To the second:

> kör på rek

Translation: ok, go with the recommendation, both times.

## What follows

- `ratchet.evidence-before-done` gets two sentences. It is a core rule, tightened, and no rule is added: the experimental rules are at their cap.
- It stays text only. A check cannot tell a weakened test from a corrected one. Issue #362 describes the part a check could see, which is built only once a case shows that it is needed.
- The sentence on guards in `ratchet.root-cause` stays. It says when a guard may go, also when nobody is after a pass.
