# D-2026-12-27-short-review-brief: the review assignment gives the goal and leaves the steps to the reviewer

- Date: 2026-12-27
- Decided by: Ratchet's maintainer
- Kind: decision (D)
- Replaces: none
- Amends: none
- Ends: none

## Question

The control room put this in the chat on 2026-12-27, in Swedish, as the third of three choices:

> **Föreslå den korta granskningsmallen.** Med Codex hittade båda mallarna 1 av 4 kända fel och gav inga felaktiga stopp. Sex granskningar tog 10 minuter med den korta och 95 med den långa. Underlaget är litet, men vinsten är stor. **Rek: ja.** Den kommer i en egen PR, så att den inte försenar 0.23.

Translation:

> **Propose the short review template.** With Codex, both templates found 1 of 4 known faults and gave no wrong stops. Six reviews took 10 minutes with the short one and 95 with the long. The evidence is small, but the gain is large. **Recommendation: yes.** It comes in a pull request of its own, so that it does not delay 0.23.

## Answer

> kör på rek

Translation: go with the recommendation.

## What follows

- `maintain/review-brief.md` says what the reviewer is to find out, what to read, what blocks and how to end. It no longer orders a run of the full suite, `checks/expected_tests.py` and `checks/mutate.py`: the job `own` runs them on the pull request merged into its base, and the reviewer reads the result.
- The evidence is one reviewer, Codex, on four known faults (issue #355). The maintainer ended the trial after Codex's half was known and before Gemini's. The short text that was tried pointed at a folder with everything ready. This one also has the reviewer fetch the code and check its head and its base, so it is longer, and it has not been tried itself.
- The template is held to 500 words by a test, so that it grows only on purpose.
- Fixed before the first review with it: for the first ten pull requests merged after a review with this template, each fault found after the review is held against the template it replaced. If a step that was taken out would have shown the fault, that step comes back. The ten are recorded in issue #370, apart from the ten of issue #356.
