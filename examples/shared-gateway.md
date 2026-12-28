# A proposed shared-gateway example for AEE

Two services, B and C, share a host. A caller has a receipt for an invoice
request and B has a matching admission receipt. Can a reviewer tell which
service the gateway selected, what it sent and whether B allowed
that particular attempt?

[AEE -04, Section 11][aee-shared] explains why the host and request digest
alone cannot identify the intended backend. [Section 14][aee-open] leaves
the scope of a gateway forwarding statement open. This example separates
three claims so a reviewer can keep the findings that survive a gap in
the evidence.

The gateway records, attempt identifier, stream binding and B's companion
record below are proposals for discussion. They add no requirements to AEE.
The full example has yet to be implemented. For a first reading, start
with the [questions alone](shared-gateway-review.md).

## 1. Three separate claims

| Claim | Evidence in this example | Limit |
| --- | --- | --- |
| G selected B for this attempt. | An accepted selection record S for this attempt, naming B and the claimed snapshot. | Whether G followed the active routing policy also depends on the configuration it used. |
| G observed transmission of the complete request toward B. | An accepted egress record E from the specified interface, bound to an authenticated B endpoint. | The request could still fail to arrive. |
| B allowed this attempt. | B's verified `admission` receipt with decision `allow`, reliably tied to this attempt. | B could allow a request without the application ever creating an invoice. |

The reviewer verifies each signature under the expected key and checks
who may make that observation, where it was made and which attempt it covers.
Section 4 explains how to compare the records without conflating the claims.

## 2. Request and routing case

Use the [AEE -04 Appendix A.5][aee-request] `POST /invoices` request to
`api.customer.example`. Services B and C both declare that host. Gateway G
routes authenticated blue tenants to B and green tenants to C. This example
deliberately puts tenant context outside the fields covered by
`call_digest`. Two requests with the same digest can therefore take
different routes.

Let `r` be the three fields identifying caller receipt 3. Let `d` be the
digest bytes from its separate `call_digest` field.

```text
r.issuer:      https://harness.example/issuer
r.seq:         3
r.record-hash: 6724c98d2b78fe984db24ce2d8cb63cc214171928ec4f9ebb09770e3d9196fa7
d:             544d017602d3f2c25b263dc8b8a7c124a27f447f9820363ba99793d5baeda60f
```

For this [HTTP binding][aee-http], `d` is SHA-256 of the deterministic
CBOR array `[method, request-target, content-digest]`. Caller receipt 3
records `allow` and `egress_host=api.customer.example`. That decision
belongs to the caller. B makes its own decision.

For each attempt, worker G/7 replaces any incoming attempt label with a fresh
128-bit identifier `a` and passes it to the backend. Fix the target attempt before
looking for a matching decision. In this example the reviewer starts with
G/7's accepted assignment of `a` to that attempt for `r`. A copied
label alone cannot identify the delivery that reached B.

## 3. Evidence supplied to the relying party

### Caller and receiving service

For a full [Linked Bundle][aee-bundle] check, supply separately verifiable
Bundles for the caller and B, together with the required trust, policy and
out-of-band inputs. Include applicable signed tree sizes and roots where
precedence is to be established. The pair in [A.5][aee-request] and
[A.7][aee-pair] illustrates the link. A.7 identifies the additional epoch
and policy evidence needed for full verification.

B authenticates the caller and computes its own receive-side digest.
Its ingress decision point records `allow` or `block` in an `admission`
receipt D. In this example D carries `caller_ref=r`. Apply the
[admission rules][aee-admission], including `admission_basis` where
required. A fresh `a` does not reset the atomic check for a previously
recorded `caller_ref` in B's own Evidence Chain.

Perform the applicable [linking][aee-linking] and [Linked Verification][aee-linked]
checks, including `principal_link`, `txn`, `actor_chain`, host and digest.
Keep the AEE result separate from the four questions in Section 4.
A linked pair can pass with a `block` at B. A failure to supply
B's evidence leaves the reviewer without a decision for that attempt.
See [the scope of PASS][aee-pass].

### Applicable configuration

The gateway operator signs snapshot 17, containing the tenant routing rules,
distinct authenticated TLS identities for B and C, the egress observation
point, and the scope and validity for worker G/7. Let `k` be SHA-256 of the
snapshot's deterministic CBOR payload.

G/7 records activation of `k` at local sequence 40 and pins `k` in the
attempt's live context for selection and egress. Supply the snapshot and
signed worker history through sequence 42. The recipient rehashes the snapshot
and checks the recorded activation and attempt bindings.

This example requires capture of every relevant activation and a binding to
the configuration actually used. Sequence continuity and signatures alone do
not establish either property. They require accepted observation evidence or
an explicit trust premise about the instrumentation. A current configuration
pointer is insufficient to identify an earlier attempt's applicable rules.

If complete activation capture or binding to actual use is unresolved, the
applicable configuration remains unknown under these assumptions. Preserve separately supported findings.

For this example, a separate trust policy names B's TLS identity, G/7's
transmit interface and the keys accepted for each role at the relevant
time. Check the authenticated peer and the observation point against that
policy. This gives the reviewer a basis for those checks even if the
activation history for `k` is incomplete. If a required identity or observation point
depends solely on an unresolved snapshot, a link that needs it stays unknown.

### Selection and egress records

G/7 uses separate keys for the routing decision and the transmit observation.
The relying party assesses each role separately. At sequence 41 the routing
component signs the selection.

```text
S = route_selected(r, a, d_in, k, tenant=blue, selected=B)
```

At sequence 42 the transmit observer signs the egress record only after
observing the complete request leave the specified interface.

```text
E = egress_observed(H(S), r, a, d_out, k, peer=B, stream_binding)
```

Both records cover their type, worker, sequence and observation time.
`H(S)` is SHA-256 of the exact retained signed COSE_Sign1 bytes of S.
This is a local reference in the example. It differs in purpose from
the AEE record hash, statement digest and HTTP `call_digest`.

This bounded HTTP/2 fixture uses a request with content and no trailers. The
transmit observer maps its HEADERS/CONTINUATION and DATA frames through the
final DATA frame with END_STREAM to TLS records, and observes those records
leave G's upstream interface. A queue entry, local write or
partial send is insufficient. A broader fixture would need to
handle terminal HEADERS and trailers as well. [RFC 9113, Section 8.1][http2]

### B's companion record

Use one fresh mutually authenticated TLS 1.3 connection per attempt.
Use the channel binding for a single authentication mechanism instance
and close the connection immediately when the upper-layer protocol ends.
Each endpoint derives the following value.

```text
stream_binding =
  SHA-256(deterministic-CBOR(
    ["sijil-gw-example-v1", tls-exporter, stream-id]))
```

Use the 32-byte `tls-exporter` channel binding defined by [RFC 9266,
Section 2][tls] and observe [Section 4.1][tls-use]. Encode the exporter
as a CBOR byte string and `stream-id` as an unsigned integer.

B's TLS peer is G/7. B separately authenticates the original caller.
B signs a companion record T naming D by issuer, sequence and record hash.
T also carries `r`, `a`, B's measured digest `d_B`, the authenticated
peer G/7 and B's derived stream binding. Supply S, E and T alongside the
Linked Bundle. They are outside the AEE Bundle format.

A reviewer can tie D to the target through an accepted E and T, or by a
separate accepted basis that survives removing E. For example, assume a
trusted connection record binds G/7's target attempt to a particular
session and stream independently of the transmit observer. T binds D to
that same session and stream at B. This can identify the decision without
establishing which interface observed transmission. The exercise stipulates
this extra evidence only where stated. The label `a` in T by itself does
not supply that evidence.

## 4. How to evaluate a claim

First record what the supplied objects say. For example, compare the
selection reference in E with the hash of the supplied S. Then ask which
observations the relying party accepts. A matching reference can survive
even when the underlying observation cannot establish a link between events.

Use **yes** if the evidence establishes the exact claim, **no** if it
establishes the contrary and **unknown** if it settles neither. A missing
record or an unacceptable observer leaves a gap. A verified mismatch can
refute a link between a particular pair without ruling out another record.

For each claim, check the relevant signatures, role, validity, observation
point and attempt binding. Compare only the fields needed by that claim.
For an unchanged request, the complete positive example requires

```text
d = d_in = d_out = d_B
```

The caller, G's ingress, G's egress and B compute these values separately.
For the proposed transport link, also check the two authenticated peer
identities and both endpoints' stream bindings. A shared TLS terminator
would identify the proxy at that boundary.

| Question | What the reviewer tests |
| --- | --- |
| Q1. Did B allow the target attempt? | Identify D for that attempt. A verified `allow` supports the claim and a verified `block` refutes it. Without a reliable association, the target decision is unknown. |
| Q2. Does the supplied E describe the same delivery as the decision identified by T and D? | Require an accepted interface observation and an accepted decision with its companion. Compare `r`, attempt, digest, peers and stream binding. An established difference in attempt or stream refutes this pairing even when the contents match. |
| Q3. Can we identify the configuration G/7 actually used? | Check snapshot identity, scope, validity, activation coverage and the binding to actual use. Whether the route complied with that configuration is a further question. |
| Q4. Does the supplied S correspond to the transmission observed in E? | Require an accepted selection and an adequate transmit observation. Check the exact signed selection reference, worker, attempt, `r`, digest, snapshot identifier and backend. Matching identifiers alone cannot establish activation. |

**Worked example (C3 and C5).** G/7 observed transmission of attempt `a1`. The only supplied decision
is an authenticated `allow` for attempt `a2` on another connection. Both
requests have the same content. The supplied records identify different
deliveries, so Q2 is **no**. Nothing supplied tells us whether the service
allowed `a1`, so Q1 is **unknown**. Now remove the decision and its companion.
Q2 becomes **unknown** because there is no longer a pair to compare. Q1
stays **unknown**. Neither result says whether an invoice was created.

If E names a different signed selection from the supplied S, Q4 concerns
that supplied S. When the referenced object is unavailable, its contents
remain unknown. Re-signing unchanged content can produce different signed
bytes. A mismatch alone does not establish a change of routing intent.

## 5. Counterexamples and expected findings

Treat each row as a separate history. The reviewer can use only the
evidence supplied, even when the scenario tells us what actually happened.

| Case | Expected finding |
| --- | --- |
| G selects B. The upstream connection fails before transmission. | Selection is supported. The missing record on its own leaves transmission unknown. |
| G observes egress to B. B records `block`. | Retain observed transmission and B's refusal. Without B's decision evidence, admission stays unknown. |
| G sends to C. B admits an identical request carrying the same caller reference through another permitted ingress. | With the caller's Bundle and B's Bundle supplied, but C's admission absent, ordinary Linked Verification may pass. B's peer and stream evidence do not link that admission to G's egress to C. |
| A retry reuses `r` and `d` with a fresh `a`. | Keep the two deliveries separate. If both admissions name the same caller receipt in one Linked Bundle, check 4 in Section 9.1 fails with `E_CALLER_MISMATCH`. |
| Snapshots 17 and 18 route blue differently and only a current pointer is available. | The applicable configuration is unknown. Preserve any separately verified admission finding from B. |
| G rewrites the path to `/v2/invoices`. | Retain both digests. With both receipts present and the caller reference resolved, the changed digest yields `E_CALL_MISMATCH`. A transformation claim needs separate evidence. |

## 6. Review controls

The [review sheet](shared-gateway-review.md) gives ten variations on the
same request. Keep the four findings separate in each one. A reviewer can
report an accepted link to a refusal, or an independently established
decision with an unresolved interface observation.

[Research materials][research] cover synthetic signed records and local
HTTP/2 over TLS experiments at the endpoints. They do not demonstrate
interface capture, complete activation history or full Linked Verification.
The [single Bundle in A.10][aee-single] and its [test verifier][vectors]
are a separate exercise. That verifier does not implement admission or
Linked Verification.

## 7. Questions before implementation

1. What exact signed encodings, key-role bindings and verification rules should
   the selection, egress and companion records use?
2. What instrumentation can establish the mapping from HTTP/2 frames to TLS
   records and observed interface transmission, including partial sends?
3. What basis will support complete activation capture and actual use of the
   pinned configuration for an attempt?
4. How should a consumer report each supported, conflicting or unresolved
   claim while preserving useful findings from the other boundaries?

[aee-open]: https://www.ietf.org/archive/id/draft-thaha-scitt-agent-execution-evidence-04.html#section-14
[aee-shared]: https://www.ietf.org/archive/id/draft-thaha-scitt-agent-execution-evidence-04.html#section-11
[aee-request]: https://www.ietf.org/archive/id/draft-thaha-scitt-agent-execution-evidence-04.html#appendix-A.5
[aee-pair]: https://www.ietf.org/archive/id/draft-thaha-scitt-agent-execution-evidence-04.html#appendix-A.7
[aee-http]: https://www.ietf.org/archive/id/draft-thaha-scitt-agent-execution-evidence-04.html#section-6.7
[aee-admission]: https://www.ietf.org/archive/id/draft-thaha-scitt-agent-execution-evidence-04.html#section-6.7.2
[aee-linking]: https://www.ietf.org/archive/id/draft-thaha-scitt-agent-execution-evidence-04.html#section-6.7.3
[aee-bundle]: https://www.ietf.org/archive/id/draft-thaha-scitt-agent-execution-evidence-04.html#section-8
[aee-linked]: https://www.ietf.org/archive/id/draft-thaha-scitt-agent-execution-evidence-04.html#section-9.1
[aee-pass]: https://www.ietf.org/archive/id/draft-thaha-scitt-agent-execution-evidence-04.html#section-9.2
[aee-single]: https://www.ietf.org/archive/id/draft-thaha-scitt-agent-execution-evidence-04.html#appendix-A.10
[http2]: https://www.rfc-editor.org/rfc/rfc9113.html#section-8.1
[tls]: https://www.rfc-editor.org/rfc/rfc9266.html#section-2
[tls-use]: https://www.rfc-editor.org/rfc/rfc9266.html#section-4.1
[vectors]: https://github.com/devinwarp/sijil-ietf/tree/a457decb4c2e76501d0ab141915cdaf5e53beb3d/vectors
[research]: https://github.com/MikhailSergeev369/sijil-ietf/blob/09fa1190be72851faba5b206bbfeef4a43710e44/reproductions/shared-gateway-2026-12-10/REPRODUCE.md
