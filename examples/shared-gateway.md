# A proposed shared-gateway example for AEE

**Status:** a documentation proposal for AEE -04 discussion. The record names
and fields are illustrative, not normative. Separate synthetic controls and
local TLS endpoint experiments are linked below; the full fixture remains
unimplemented.

AEE -03 leaves open what a gateway forwarding statement should establish:
route selection or observed egress, and how a recipient identifies the
configuration that applied. [AEE -03, open issues][aee-open] Its shared-host
discussion also explains why a matching request digest and a declared host may
not identify the selected backend. This example develops that specific
question. [AEE -03, shared front ends][aee-shared]

## 1. Three separate claims

| Claim | Proposed evidence | Boundary |
| --- | --- | --- |
| G selected B for this attempt. | G's signed selection record, tied to the attempt and applicable configuration. | A routing decision does not establish transmission. |
| G observed a complete transmission toward an authenticated B endpoint. | G's signed egress record from the specified transmit observer. | Egress observation does not itself establish B's receipt, admission or execution. |
| B admitted this attempt. | B's verified admission with decision `allow`, plus a companion record linking the admission to this transport attempt. | Admission does not establish that the application created an invoice. |

These conclusions depend on the accepted observation and configuration
assumptions below. A valid signature authenticates a record; accepting its
runtime assertions requires an adequate basis for that observer and boundary.

## 2. Request and routing case

Use the Appendix A `POST /invoices` request to `api.customer.example`.
Services B and C both declare that host. Gateway G routes an authenticated blue
tenant to B and a green tenant to C. In this case, tenant context is outside the
HTTP `call_digest`, so identical digest-covered requests can reach either
backend.

Let `r` identify caller receipt 3 by its Evidence Service issuer, sequence and
record hash:

```text
issuer: https://harness.example/issuer
seq: 3
record-hash: 6724c98d2b78fe984db24ce2d8cb63cc214171928ec4f9ebb09770e3d9196fa7
d: 544d017602d3f2c25b263dc8b8a7c124a27f447f9820363ba99793d5baeda60f
```

Here `d` denotes the SHA-256 digest bytes in the Appendix A HTTP
`call_digest`. It commits to the deterministic CBOR array
`[method, request-target, content-digest]`; it is not the body digest alone.
Caller receipt 3 records `allow` and
`egress_host=api.customer.example`. [AEE -03, HTTP binding and
Appendix A][aee-request]

G assigns a fresh 128-bit attempt identifier `a`, replaces any incoming value
of that identifier, and carries it to the backend. This identifier supplements
`r`; it does not replace the admission duplicate-reference rule.

## 3. Evidence supplied to the relying party

### Caller and receiving service

Supply the caller's and B's separately verifiable AEE Bundles, with the trust,
policy and out-of-band inputs required by AEE -03. Include applicable signed
tree sizes and roots where precedence is to be established.

B's admission records `caller_ref=r`, its own receive-side digest, its
decision and its admission basis. B authenticates the original caller and
applies its duplicate-reference rule. The relying party performs all applicable
Bundle verification and Linked Verification checks, including principal,
transaction and actor-chain matching. A fresh gateway attempt identifier does
not relax those checks. See [AEE -03, admission][aee-admission] and
[Linked Verification][aee-linked].

### Applicable configuration

The gateway operator signs snapshot 17, containing the tenant routing rules,
distinct authenticated TLS identities for B and C, the egress observation
point, and the scope and validity for worker G/7. Let `k` be SHA-256 of the
snapshot's deterministic CBOR payload.

G/7 records activation of `k` at local sequence 40 and pins `k` in the
attempt's live context for selection and egress. Supply the snapshot and
signed worker history through sequence 42. The recipient rehashes the snapshot
and checks the recorded activation and attempt bindings.

The fixture requires capture of every relevant activation and a binding to
the configuration actually used. Sequence continuity and signatures alone do
not establish either property. They require accepted observation evidence or
an explicit trust premise about the instrumentation. A current configuration
pointer is insufficient to identify an earlier attempt's applicable rules.

If complete activation capture or binding to actual use is unresolved, the
applicable configuration remains unknown under this fixture's verification
path. Preserve separately supported findings.

### Selection and egress records

At sequence 41, G/7 signs:

```text
S = route_selected(r, a, d_in, k, tenant=blue, selected=B)
```

At sequence 42, it signs:

```text
E = egress_observed(H(S), r, a, d_out, k, peer=B, stream_binding)
```

Both records cover their type, worker, sequence and observation time.
`H(S)` is SHA-256 of the exact retained signed COSE_Sign1 bytes of S.

This bounded HTTP/2 fixture uses a request with content and no trailers. The
transmit observer maps its HEADERS/CONTINUATION and DATA frames through the
final DATA frame with END_STREAM to TLS records, and observes those records
leave G's upstream interface. Only that observation triggers E. A queue entry,
local write or partial send is insufficient. A broader fixture would need to
handle terminal HEADERS and trailers as well. [RFC 9113, Section 8.1][http2]

### B's companion record

Use one fresh mutually authenticated TLS 1.3 connection per attempt and close
it after the exchange. Each endpoint derives:

```text
stream_binding =
  SHA-256(deterministic-CBOR(
    ["sijil-gw-example-v1", tls-exporter, stream-id]))
```

Use the 32-byte `tls-exporter` channel binding defined by [RFC 9266,
Section 2][tls]. For this proposed binding, encode it as a CBOR byte string and
`stream-id` as an unsigned integer. The RFC's connection-use restriction is
retained; this example does not reuse one binding across authentication
instances. [RFC 9266, Section 4.1][tls-use]

B's TLS peer is G/7. B separately authenticates the original caller under its
admission procedure. B signs a companion record containing the admission's
issuer, sequence and record hash, plus `r`, `a`, its measured digest
`d_B`, authenticated peer G/7 and its derived stream binding. The proposed
gateway and companion records accompany the Linked Bundle.

## 4. Positive condition and limits

A positive result for all three claims requires **B's admission decision to be
`allow`**. Verifying a signed `block` record does not meet that condition.
Evaluate the link of B's decision to the attempt separately from its value:
a verified `block` may be linked without establishing admission with `allow`.

Check signatures and each key's accepted role and validity under the declared
time basis. For egress, check that the relying party accepts the observer's
key for G/7 and the specified observation point. Key-role acceptance is
separate from the basis for relying on runtime assertions.
Match the snapshot, selection hash, caller reference, attempt
identifier, selected backend, authenticated peer identities and stream binding.
With no change to fields covered by `call_digest`, require:

```text
d = d_in = d_out = d_B
```

Compute these values separately at the caller, G's ingress, G's egress and B.
Under accepted observer and configuration-binding assumptions, the matched
records support the three claims separately. If TLS terminates at a shared
proxy, G's observation identifies that proxy. An invoice-creation claim needs
application evidence.

## 5. Counterexamples and expected findings

| Case | Expected finding |
| --- | --- |
| G selects B; the upstream connection fails before transmission. | Selection is supported. A missing egress record alone leaves transmission unknown. |
| G observes egress to B; B records `block`. | Retain observed transmission and B's refusal. A missing B record would instead leave admission unknown. |
| G sends to C; B admits an identical request carrying the same caller reference through another permitted ingress. | With the caller's Bundle and B's Bundle supplied, but C's admission absent, ordinary Linked Verification may pass. B's peer and stream evidence do not link that admission to G's egress to C. |
| A retry reuses `r` and `d` with a fresh `a`. | Do not pair the first egress with the retry's admission. The new attempt identifier does not reset B's duplicate-reference rule. |
| Snapshots 17 and 18 route blue differently; only a current pointer is available. | The applicable configuration is unknown. Preserve any separately verified admission finding from B. |
| G rewrites the path to `/v2/invoices`. | Retain both digests. Ordinary caller-to-B Linked Verification reports a digest mismatch; a transformation claim requires separate evidence. |

## 6. Review controls

The [companion review cases](shared-gateway-review.md) separate decision value,
transport correlation, observation adequacy and configuration applicability.
The [research reproduction instructions][research] describe synthetic signed
records and local HTTP/2/TLS endpoint experiments. They do not establish
interface-level egress, complete activation capture or full Linked Verification.

## 7. Questions before implementation

1. What exact signed encodings, key-role bindings and verification rules should
   the selection, egress and companion records use?
2. What instrumentation can establish the mapping from HTTP/2 frames to TLS
   records and observed interface transmission, including partial sends?
3. What basis will support complete activation capture and actual use of the
   pinned configuration for an attempt?
4. How should a consumer report each supported, conflicting or unresolved
   claim while preserving useful findings from the other boundaries?

The existing complete-Bundle vector and author-supplied test verifier are a
separate baseline, pinned at
[`f71ff596f3ed23a9025e6d282c41bd758dfe2784`][vectors].
That verifier does not implement admission or Linked Verification. Running it
would not implement or validate the proposed gateway fixture. [AEE -03,
Complete Bundle][aee-bundle]

[aee-open]: https://github.com/devinwarp/sijil-ietf/blob/8993051fca6cc4db5bf0750a03f6f708c2365cfe/draft-thaha-scitt-agent-execution-evidence-03.md#L1626-L1627
[aee-shared]: https://github.com/devinwarp/sijil-ietf/blob/8993051fca6cc4db5bf0750a03f6f708c2365cfe/draft-thaha-scitt-agent-execution-evidence-03.md#L1474-L1476
[aee-request]: https://github.com/devinwarp/sijil-ietf/blob/8993051fca6cc4db5bf0750a03f6f708c2365cfe/draft-thaha-scitt-agent-execution-evidence-03.md#L1778-L1784
[aee-admission]: https://github.com/devinwarp/sijil-ietf/blob/8993051fca6cc4db5bf0750a03f6f708c2365cfe/draft-thaha-scitt-agent-execution-evidence-03.md#L1095-L1108
[aee-linked]: https://github.com/devinwarp/sijil-ietf/blob/8993051fca6cc4db5bf0750a03f6f708c2365cfe/draft-thaha-scitt-agent-execution-evidence-03.md#L1391-L1416
[aee-bundle]: https://github.com/devinwarp/sijil-ietf/blob/8993051fca6cc4db5bf0750a03f6f708c2365cfe/draft-thaha-scitt-agent-execution-evidence-03.md#L1855-L1857
[http2]: https://www.rfc-editor.org/rfc/rfc9113.html#section-8.1
[tls]: https://www.rfc-editor.org/rfc/rfc9266.html#section-2
[tls-use]: https://www.rfc-editor.org/rfc/rfc9266.html#section-4.1
[vectors]: https://github.com/devinwarp/sijil-ietf/tree/f71ff596f3ed23a9025e6d282c41bd758dfe2784/vectors

[research]: https://github.com/MikhailSergeev369/sijil-ietf/blob/09fa1190be72851faba5b206bbfeef4a43710e44/reproductions/shared-gateway-2026-12-10/REPRODUCE.md
