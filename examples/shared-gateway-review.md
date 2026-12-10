# Shared-gateway review cases (illustrative)

These are semantic review questions, not AEE wire vectors. Assume accepted keys, adequate observations, matching caller reference and digests, and applicable configuration unless a case explicitly changes them. Evaluate the decision of B for the target attempt separately from the link between supplied records. A missing basis is unknown, not a contradiction. A signed record about another attempt does not establish the target decision.

| Case | Change from baseline |
| --- | --- |
| C1 | B signs allow for the same attempt and stream binding. |
| C2 | B signs block for the same attempt and stream binding. |
| C3 | B signs allow for a different attempt and stream binding; content is identical. |
| C4a | Egress key is not accepted for the observation point; independent accepted B evidence identifies the target attempt and allow. |
| C4b | Same as C4a, but no independent basis identifies B's decision with the target attempt. |
| C5 | B's record is missing. |
| C6 | Egress and B match, but the activation capture premise is unresolved. |
| C7 | Egress and B match, but the selection hash refers to a different signed selection. |
| C8a | Egress record describes endpoint receipt rather than the required interface observation; independent accepted B evidence identifies the target attempt and allow. |
| C8b | Same as C8a, but no independent basis identifies B's decision with the target attempt. |

For C4a/b and C8a/b, assume independent accepted actual-use and activation evidence for configuration; do not derive configuration from the inadequate egress record. For each case report: target admission with allow, egress-to-decision link, applicable configuration, and selection-to-egress link. State any additional premise needed. Treat these as separate questions; do not infer execution.

For an independent first reading, record answers before consulting the research results or reference evaluator. The expected answers are maintained separately by the contributor; this is a proposed review exercise, not a completed blind study.

[Research materials and reproduction instructions](https://github.com/MikhailSergeev369/sijil-ietf/blob/09fa1190be72851faba5b206bbfeef4a43710e44/reproductions/shared-gateway-2026-12-10/REPRODUCE.md). The full fixture, including interface observation and Linked Verification, is not implemented.
