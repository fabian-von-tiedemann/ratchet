# D-2026-12-29-tests-apart: the tests stand in checks/tests/, and a decision in an issue with no file turns the nightly scan red

<!-- generated:status -->
Status: amended by D-2026-12-29-posts-name-their-decision (point 2, on what the nightly scan looks for)
<!-- /generated:status -->

- Date: 2026-12-29
- Decided by: Ratchet's maintainer
- Kind: decision (D)
- Replaces: none
- Amends: none
- Ends: none

## Question

The maintainer asked, in Swedish, which of the many files in `checks/` a project gets and which only this repo needs, why few decisions had been written lately when a check holds the rule, and whether the tests could be told apart from the checks:

> och kan vi strukturera upp så att man ser vad som är test och vad som är checkar. fixtures har ju en egen mapp t ex

The control room answered that the check reads only the decision files that exist, and that some decisions since 2026-12-20 had been written in issues instead. It then put two choices:

> 1. **Flytta testerna till `checks/tests/`.** Rek: ja. Jag skriver en plan, Codex granskar den, och sedan bygger jag.
> 2. **Bygga kontrollen för beslut som saknar fil.** Rek: ja, efter flytten, så att den hamnar rätt från början.

Translation:

> and can we structure it so that one sees what is a test and what is a check. fixtures have a folder of their own, for example

> 1. **Move the tests to `checks/tests/`.** Recommendation: yes. I write a plan, Codex reviews it, and then I build it.
> 2. **Build the check for decisions that have no file.** Recommendation: yes, after the move, so that it lands in the right place from the start.

## Answer

> ja på båda, kör på rek

Translation: yes to both, go with the recommendations.

## What follows

- **Point 1,** #378: the tests and their helper stand in `checks/tests/`. Every script keeps its path, so nothing changes for a project. The control room had said before the answer that the pull request would be red in `base` and wait for the maintainer's bypass.
- **Point 2,** #379: the nightly scan, which reads every issue and pull request already, is red on one that says "Decision (D)" and names no decision file. It does not see a decision that nobody wrote down. Its plan is reviewed before it is built.
- (P) The decisions since 2026-12-20 that stand only in issues get their files first, in a pull request of their own.
