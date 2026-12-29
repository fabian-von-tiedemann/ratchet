# D-2026-12-29-posts-name-their-decision: a paragraph in a post that tells of a decision names its file, and git reads the config for init.py

- Date: 2026-12-29
- Decided by: Ratchet's maintainer
- Kind: decision (D)
- Replaces: none
- Amends: D-2026-12-29-tests-apart (point 2, on what the nightly scan looks for)
- Ends: none

## Question

### 1. What the scan looks for

The control room had tried the check of #379 on every post in this repo. Looking for "Decision (D)" alone, it found one of the four cases that the issue names: most were written as "the maintainer decided" or "said yes". It put this to the maintainer on 2026-12-29, in Swedish, as the first of four choices:

> **Bygg #379 bredare.** Den letar då även efter de fraserna och kräver att beslutsfilen nämns i samma stycke. Då hittas alla fyra. Nackdelar: den larmar ibland i onödan, missar andra ordval, och jag måste först lägga till länkar i ungefär 20 inlägg. **Rek: ja.**

Translation:

> **Build #379 wider.** It then also looks for those phrases, and asks for the decision file to be named in the same paragraph. Then all four are found. Drawbacks: it sometimes raises an alarm for nothing, misses other wordings, and I must first add links in about 20 posts. **Recommendation: yes.**

### 2. How init.py reads the git config

The check found a choice of 2026-12-27 that stood only in #365. The control room had put it in the chat that day, in Swedish:

> ska git läsa inställningsfilen åt `init.py`, och kravet i #363 ändras så att projektet får rätt namn i stället för mappens? **Rek: ja.**

Translation:

> shall git read the config file for `init.py`, and the requirement in #363 change so that the project gets the right name instead of the folder's? **Recommendation: yes.**

## Answer

To the first, 2026-12-29:

> kör på rek

Translation: go with the recommendation.

To the second, 2026-12-27:

> ja

Translation: yes.

## What follows

- **Point 1:** `maintain/scan_posts.py` is red on a post by the agents' or the maintainer's account with a paragraph that tells of a decision, in one of a few fixed phrases, and names no file in `decisions/`. [maintain/README.md](../maintain/README.md#scan_postspy) lists the phrases and what it does not see.
- (P) A post has seven days before it is red, so that the file can come with the pull request that carries the decision out. Posts from before 2026-12-20 are not read for this.
- The posts that lacked their file have it named, by an edit of the agents' own text.
- **Point 2** was built in #365.
