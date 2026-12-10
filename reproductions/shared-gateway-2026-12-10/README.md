# Shared-gateway research note for AEE -04
10 December 2026

This is a bounded research note accompanying [PR #9](https://github.com/devinwarp/sijil-ietf/pull/9), not an implementation of AEE. The original PR remains unchanged.

Signed synthetic records and separate local HTTP/2/TLS endpoint experiments were explored. The internal consolidated review recorded 85/85 comparisons with expected outcomes, including repeated and alternative evaluations; these are not 85 unique cases. The full reproduction inputs are not yet published on this branch.

The proposed distinctions are:
- Signature validity, observer-key acceptance for the gateway and observation point, and the basis for relying on runtime observations.
- Activation-history capture completeness and binding to the exact snapshot actually used at each stage. If either is unresolved under this fixture's verification path, configuration applicability remains unknown.
- Request content versus transport attempt identity. The local TLS experiment distinguished two connections with identical content and stream IDs using exporter-based bindings.
- The decision value versus its link to the attempt: a verified block may be positively linked without establishing allow.
- Selection-to-egress and egress-to-decision links are separately evaluated.

Limits: no interface-level egress capture, no full Linked Verification, no external independent reproduction. Monitor completeness is a premise, actual-use and admission records are synthetic. Endpoint observations are not interface observations. Illustrative JSON encoding is not proposed AEE encoding.

The separate [Complete Bundle reproduction](https://github.com/devinwarp/sijil-ietf/pull/9#issuecomment-7387800083) at f71ff59 on 3 December matched all 36 expected outcomes (12 PASS, 24 expected rejections). It was not rerun for this research.
