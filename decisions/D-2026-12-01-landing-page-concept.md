# D-2026-12-01-landing-page-concept: the landing page says what Ratchet is for, under five headings

- Date: 2026-12-01
- Decided by: Ratchet's maintainer
- Kind: decision (D)
- Replaces: none
- Amends: D-2026-11-24-landing-page-pass (the page has five second-level headings, and the example stands on the first screen)
- Ends: none

## Question

To be filled in on approval.

## Answer

To be filled in on approval.

## What follows

Everything here is a proposal (P) until the maintainer's question and answer stand above and the pull request is merged.

- **The page tells one story, in this order:** who it is for, the example of an instruction against a check, and the one button; the problem; what you get; where it fits beside skills; how to start; the values; the principles; who is behind it.
- **One limit of `checks/test_pages.py` is loosened:** the page has five `h2`, not four. They are "What you get", "Where it fits", "Start here", "The principles" and "Who is behind it". "How it works" is no longer a heading, since its example stands on the first screen.
- **The word cap stays** under 1100 words outside the CSS, and the one button stays "Try it on your repo".
- **The page no longer says that Ratchet ships no scanner,** since `checks/secret_scan.py` is one. The test still fails a page that says so while `ratchet.no-secrets` has a reference check.
- **No text of `values.json` changes.** The values and the principles stand lower on the page, word for word.
