# Agent Execution Evidence — Internet-Drafts

This repository holds two individual Internet-Drafts on verifiable evidence for
AI agent runs. They are working documents, not standards; feedback is welcome on
the relevant working-group lists or via GitHub issues.

| Draft | Intended WG | Formats |
| --- | --- | --- |
| `draft-thaha-scitt-agent-execution-evidence` | SCITT | [.txt](draft-thaha-scitt-agent-execution-evidence-03.txt) · [.html](draft-thaha-scitt-agent-execution-evidence-03.html) · [.xml](draft-thaha-scitt-agent-execution-evidence-03.xml) |
| `draft-thaha-wimse-agent-evidence-binding` | WIMSE | [.txt](draft-thaha-wimse-agent-evidence-binding-04.txt) · [.html](draft-thaha-wimse-agent-evidence-binding-04.html) · [.xml](draft-thaha-wimse-agent-evidence-binding-04.xml) |

## What the drafts do

**Agent Execution Evidence** (SCITT draft, Standards Track) defines eleven
Signed Statement types — Agent Registration, Model Provider, Agent Credential,
Serving Party Credential, Policy Pack, Configuration Integrity, Configuration
Drift, Execution Receipt, Execution Epoch, Assurance and Revocation — that
record what an autonomous or semi-autonomous agent actually did, registered on
a SCITT Transparency Service (RFC 9943/9942) so the trail is tamper-evident. It
specifies how an agent is identified: a long-term `logical_agent_id` issued by
an Agent Registration Authority, mapped to the runtime identities an agent
presents in different trust domains. It also defines admission records made
where a call is received, the linking of records for requests that pass
between agents of different operators, sub-agents, and a Supervisory Authority
that can restrict, suspend or withdraw assurance.

**Evidence Binding** (WIMSE draft, Informational) is deliberately narrow: it
defines one workload-credential claim, `aee_evidence`, that binds the
authenticated runtime identity to a `logical_agent_id`, the expected Evidence
Service and the policy in force — plus one in-toto predicate type that carries
the corresponding Execution Receipt. It describes how a service admits an
agent's call by checking its assurance at the moment of the request, and
defines one HTTP field, `AEE-Caller-Ref`, that links each call to the caller's
evidence. It defines no retrieval protocol, registry, status service or audit
schema.

## Discussion

- SCITT: scitt@ietf.org — https://mailarchive.ietf.org/arch/browse/scitt/
- WIMSE: wimse@ietf.org — https://mailarchive.ietf.org/arch/browse/wimse/

## Building

```
pip install xml2rfc cbor2 pynacl
gem install kramdown-rfc            # or build from https://github.com/cabo/kramdown-rfc
kramdown-rfc2629 --v3 draft-thaha-scitt-agent-execution-evidence-03.md > draft-thaha-scitt-agent-execution-evidence-03.xml
xml2rfc --text --pagination --html draft-thaha-scitt-agent-execution-evidence-03.xml
```

All references are defined inline in the YAML front matter, so no network access
is needed at build time except the two BCP 14 references added by
`{::boilerplate bcp14-tagged}`; `.refcache/` carries those bibxml files so the
build also works offline. `idnits` is a useful sanity check on each `.txt`.

## Test vectors

The files in `vectors/` are the vectors of Appendix A of the -03 revision of the
SCITT draft, which is posted. Appendix A pins them to commit
`f71ff596f3ed23a9025e6d282c41bd758dfe2784` of this repository and lists the
SHA-256 of each file at that commit. Later commits add the draft files only and
leave `vectors/` unchanged.

`vectors/make_vectors.py` generates the individual records (Ed25519,
deterministic test seeds, not for any other use); `vectors/vectors.txt` and the
five `.cose` files are its output, written to the current directory. The Agent
Credential revocation vector was contributed by Tymofii Pidlisnyi.

`vectors/test_bundle.py` builds a Bundle from those records, writes it to
`vectors/complete-bundle.cbor`, and runs passing and failing cases against it.
With Python 3.11 or later, from the repository root:

```
uv run --with cbor2 --with pynacl python vectors/test_bundle.py
```

It is a test verifier, not a product and not an independent implementation. It
covers verification steps 1 to 14 only as far as this Bundle and its test cases
need, and does not implement Sub-agents, admission, delegation status or Linked
Verification. The drafts define no format for a signed tree size and root, so
the script uses one made only for the test.

## Proposed examples

- [Shared gateway: selection, observed egress and admission](examples/shared-gateway.md)
  is a design proposal for discussion. The fixture has not been implemented or run.

## Status

Both drafts are individual submissions intended for discussion in the SCITT and
WIMSE working groups. At the time of this update, the latest posted revisions are
-03 of the SCITT draft and -04 of the WIMSE draft. Discussion takes place on the
lists above.
