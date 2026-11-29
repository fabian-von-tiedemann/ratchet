# D-2026-11-29-identity-numbers-in-scan: the secret scan also looks for identity numbers

- Date: 2026-11-29
- Decided by: Ratchet's maintainer
- Kind: decision (D)
- Replaces: none
- Amends: none
- Ends: none

## Question

Issue #61 proposes that `ratchet.no-secrets` gets a check for the personal data half of the rule as well: a scan for identity numbers with a valid checksum, where only synthetic test identities on a list pass. The control room was building the first pull request of the secret scan, `checks/secret_scan.py`, with the token and private-key kinds only. It put this, in Swedish, as the first of two choices:

> 1. **#61, personnummer i hemlighetssökningen.** Mitt råd är ja. Då skriver jag beslutet, och personnumren kommer i en senare PR.

Translation:

> 1. **#61, identity numbers in the secret scan.** My advice is yes. Then I write the decision, and the identity numbers come in a later PR.

## Answer

> ja på rek

Translation: yes to the recommendation.

## What follows

- A later pull request adds a kind to `checks/secret_scan.py`: the Swedish personnummer and samordningsnummer, with a date that exists, or the day plus 60, and a valid Luhn digit. An entry on the allow list may name such a number, since a synthetic test identity is not a secret. The list of kinds is written so that another country's form can be added as a row. Its plan is reviewed before it is built.
- The scan still does not see names or other free-text personal data, and its README says so.
- (P) Whether the ratchet of `ratchet.no-secrets` should name the second scan, as #61 proposes, is a change to a core rule. It is not decided here, and it is put to the maintainer with the plan.
