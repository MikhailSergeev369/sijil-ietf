# Shared-gateway review cases

A gateway G fronts B and C at the same host. A blue tenant sends one
invoice request. Which claims about a particular attempt can a reviewer
support from the supplied records? These are ten separate variations,
each starting from the same baseline. Do not combine them into one history.

## Four questions

| ID | Question |
| --- | --- |
| Q1 | Did B allow the target attempt? |
| Q2 | Do the supplied interface observation and B's supplied decision refer to the same delivery? |
| Q3 | Can we identify the configuration G/7 actually used for this attempt? |
| Q4 | Does the supplied selection correspond to the transmission observed at G's interface? |

Use **yes**, **no** or **unknown** for each question. Give the decisive
evidence or the missing premise. Mark a cell with `*` if another reasonable
reading changes your answer, and state that reading. Use **no** only when
the evidence establishes the opposite of the claim being tested. Use
**unknown** if a required premise is missing or unresolved, including
when evidence of activation is incomplete.

## Baseline

- An accepted record identifies the target attempt at worker G/7. Its
  signed selection S names B. A separately authorized transmit observer
  signs E, identifying the exact signed bytes of S and observing the
  complete request leave the specified interface toward authenticated B.
- B supplies an admission receipt D with decision `allow` and a companion
  T binding that receipt to the delivery. E and T agree on the caller
  reference, attempt, request digest and stream binding. Each reports the
  expected peer. A copied attempt label alone cannot establish the pairing.
- Signatures, keys, roles and observations are accepted for their stated
  purposes. A separate trust policy specifies B's TLS identity and G/7's
  transmit point independently of the routing snapshot. Activation history
  and actual-use evidence identify the applicable snapshot as 17.
- Q2 and Q4 require an accepted observation of interface transmission.
  Record a matching field or hash separately if that observation is missing.
  For Q4 compare against the S supplied for review. Q3 asks which rules
  applied, without grading compliance with those rules.

In C4a, C4b, C8a and C8b, independent evidence of activation and actual use
remains available. In the **a** variants an accepted connection record
independently binds the target to B's session and stream in T. The **b**
variants omit that record and any equivalent basis. Within each pair, D and T
stay the same. Their labels alone cannot establish that the target was
the delivery B saw. Neither version assumes execution.

## Cases

| Case | Change from the baseline |
| --- | --- |
| C1 | None. The decision is `allow` for the same attempt and stream. |
| C2 | D records `block` for that same delivery. T identifies the updated D. |
| C3 | The only D and T concern a different attempt and stream. Its decision is `allow`. Request content is identical. No decision for the target is supplied. |
| C4a | E has a valid signature, but the reviewer does not accept its key for this transmit point. The signing key and role for S remain accepted. The independent connection record is present. |
| C4b | As in C4a, with no independent connection record or equivalent evidence. |
| C5 | Both D and T are absent. There is no other decision evidence from B. |
| C6 | The snapshot identifiers match. Capture of all relevant activations is uncertain. The independent peer and observation-point policy still applies. |
| C7 | E's selection reference differs from the hash of the exact signed S supplied. The selection it names is unavailable. The configuration evidence still stands. |
| C8a | The signer is accepted, but the observation is receipt at B rather than transmission at G's interface. The reference to S still matches. The independent connection record is present. |
| C8b | As in C8a, with no independent connection record or equivalent evidence. The receipt observation itself cannot map G/7's target to B's stream. |

In C8a and C8b the submitted observation is a substitute for the required E.
An interface observer following the example would not issue E on the
basis of endpoint receipt alone.

## Record your reading

Save your answers and any assumptions before consulting earlier results.
Record which version of the questions you read and any prior exposure to
the example, discussion or answers. A semantic reading does not exercise
an AEE verifier or establish that the application created an invoice.

| Case | Q1 | Q2 | Q3 | Q4 | Evidence, assumption or alternative reading |
| --- | --- | --- | --- | --- | --- |
| C1 |  |  |  |  |  |
| C2 |  |  |  |  |  |
| C3 |  |  |  |  |  |
| C4a |  |  |  |  |  |
| C4b |  |  |  |  |  |
| C5 |  |  |  |  |  |
| C6 |  |  |  |  |  |
| C7 |  |  |  |  |  |
| C8a |  |  |  |  |  |
| C8b |  |  |  |  |  |

[Worked example and verification scope](shared-gateway.md)
