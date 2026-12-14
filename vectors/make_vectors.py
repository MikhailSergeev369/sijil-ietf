#!/usr/bin/env python3
"""Generate the test vectors in Appendix A of
draft-thaha-scitt-agent-execution-evidence-04.

Deterministic: seeds are fixed so the output is reproducible.
Requires: cbor2, pynacl.
"""
import hashlib
import cbor2
from nacl.signing import SigningKey

SHA256 = -16          # COSE algorithm identifier for SHA-256
EDDSA = -8            # COSE algorithm identifier for EdDSA
OKP, ED25519 = 1, 6   # COSE key type / curve

# ---------------------------------------------------------------- keys
harness_sk = SigningKey(bytes.fromhex("11" * 32))   # Issuer (Harness operator)
agent_sk = SigningKey(bytes.fromhex("22" * 32))     # Agent key (per-call signatures)
register_sk = SigningKey(bytes.fromhex("33" * 32))  # Agent Registration Authority
serving_sk = SigningKey(bytes.fromhex("44" * 32))   # Serving Party Evidence Service
harness_pk = bytes(harness_sk.verify_key)
register_pk = bytes(register_sk.verify_key)
serving_pk = bytes(serving_sk.verify_key)
agent_pk = bytes(agent_sk.verify_key)

HARNESS_ISS = "https://harness.example/issuer"
AGENT_ID = "wimse://agents.example.com/agent/billing-assistant"
AGENT_COSE_KEY = {1: OKP, 3: EDDSA, -1: ED25519, -2: agent_pk}
HARNESS_KID = hashlib.sha256(harness_pk).digest()[:8]
REGISTER_ISS = "https://register.example"
REGISTER_KID = hashlib.sha256(register_pk).digest()[:8]
LOGICAL_ID = "did:web:register.example:agent:billing-assistant"
SERVICE_ID = "https://api.customer.example"
SERVING_ISS = "https://api.customer.example/evidence"
SERVING_KID = hashlib.sha256(serving_pk).digest()[:8]
AGENT_KID = hashlib.sha256(agent_pk).digest()[:8]


def enc(obj):
    """Deterministic CBOR (RFC 8949, Section 4.2.1)."""
    return cbor2.dumps(obj, canonical=True)


def digest(data: bytes):
    return [SHA256, hashlib.sha256(data).digest()]


def sign1(sk, kid, claims, content_type, payload):
    """COSE_Sign1 Signed Statement per RFC 9943 Section 6."""
    phdr = {1: EDDSA, 3: content_type, 4: kid, 15: claims}
    phdr_b = enc(phdr)
    sig_structure = ["Signature1", phdr_b, b"", payload]
    sig = sk.sign(enc(sig_structure)).signature
    return cbor2.CBORTag(18, [phdr_b, {}, payload, sig])


def _head(b, i):
    """(major type, argument, next index) of the CBOR item head at b[i].
    Indefinite lengths are not accepted (KeyError)."""
    mt, ai = b[i] >> 5, b[i] & 31
    if ai < 24:
        return mt, ai, i + 1
    n = {24: 1, 25: 2, 26: 4, 27: 8}[ai]
    return mt, int.from_bytes(b[i + 1:i + 1 + n], "big"), i + 1 + n


def _skip(b, i):
    """Index after the definite-length CBOR item at b[i]."""
    mt, arg, j = _head(b, i)
    if mt in (2, 3):
        return j + arg
    for _ in range({4: arg, 5: 2 * arg, 6: 1}.get(mt, 0)):
        j = _skip(b, j)
    return j


def statement_digest_bytes(raw):
    """SHA-256 over a Signed Statement as registered: every octet as it was
    registered, except that the unprotected header is replaced in place by the
    empty map (0xa0). Nothing is decoded and re-encoded, so a statement
    registered with a non-preferred encoding keeps it. A Receipt added later
    does not change the result."""
    mt, tag, i = _head(raw, 0)
    assert (mt, tag) == (6, 18)
    mt, n, i = _head(raw, i)
    assert (mt, n) == (4, 4)
    i = _skip(raw, i)                      # protected header (a byte string)
    assert raw[i] >> 5 == 5                # unprotected header (a map)
    return digest(raw[:i] + b"\xa0" + raw[_skip(raw, i):])


def statement_digest(ss):
    """statement_digest_bytes over the preferred encoding of a statement we built."""
    return statement_digest_bytes(enc(ss))


# ------------------------------------------------------ CBOR diagnostic
def diag(o, ind=0):
    pad = "  " * ind
    if isinstance(o, cbor2.CBORTag):
        return f"{o.tag}({diag(o.value, ind)})"
    if isinstance(o, dict):
        items = [f"{pad}  {diag(k, ind+1)}: {diag(v, ind+1)}" for k, v in o.items()]
        return "{\n" + ",\n".join(items) + f"\n{pad}}}"
    if isinstance(o, list):
        if all(not isinstance(x, (dict, list, cbor2.CBORTag)) for x in o) and len(enc(o)) < 48:
            return "[" + ", ".join(diag(x, ind) for x in o) + "]"
        items = [f"{pad}  {diag(x, ind+1)}" for x in o]
        return "[\n" + ",\n".join(items) + f"\n{pad}]"
    if isinstance(o, bytes):
        return "h'" + o.hex() + "'"
    if isinstance(o, str):
        return '"' + o + '"'
    if o is None:
        return "null"
    return str(o)


out = []
def emit(title, obj):
    out.append(f"--- {title}\n{diag(obj)}\n")


# ------------------------------------------------- 1. Agent Credential
NBF, EXP = 1790000000, 1792592000  # 2026-09-21T13:33:20Z .. +30 days
pepper = b"operator-pepper-0001"
principal_hash = hashlib.sha256(pepper + b"user:alice@example.com").digest()

# ------------------------------------------------- 0. Agent Registration
registration = {
    1: 9,
    2: LOGICAL_ID,
    3: {1: 2, 2: "acme-finance.example"},          # responsible_entity (org)
    4: "lineage-7f3c2a",
    5: digest(b"<capability profile bytes>"),       # capability_profile_digest
    6: [],                                          # provider_statement_digests
    7: {1: NBF, 2: EXP + 31536000},
}
registration_payload = enc(registration)
registration_ss = sign1(register_sk, REGISTER_KID,
                        {1: REGISTER_ISS, 2: LOGICAL_ID, "aee_type": 9},
                        "application/aee-statement+cbor", registration_payload)
registration_digest = statement_digest(registration_ss)

agent_cred = {
    1: 1,                       # aee-type = agent-credential
    2: AGENT_ID,                # agent_id (runtime identity at issuance)
    3: AGENT_COSE_KEY,
    4: {1: 1, 2: principal_hash},          # principal: natural person, hashed
    5: {1: "example-harness", 2: "3.2.0"},  # harness
    6: {1: 2, 3: "example-model-2026-06", 4: "model-provider.example"},  # api
    7: {1: NBF, 2: EXP},
    9: LOGICAL_ID,                                        # logical_agent_id
    10: {1: 2, 2: "acme-finance.example"},               # responsible_entity (org)
    11: [                                                 # runtime_identities
        {1: AGENT_ID, 2: 1, 3: "agents.example.com", 4: NBF, 5: EXP},
        {1: "spiffe://prod.example.net/ns/finance/sa/billing", 2: 2,
         3: "prod.example.net", 4: NBF, 5: EXP},
    ],
    12: 2,                                                # lifecycle_class: persistent
    13: registration_digest,                              # registration_digest
}
agent_cred_payload = enc(agent_cred)
claims = {1: HARNESS_ISS, 2: AGENT_ID, "aee_type": 1}
agent_cred_ss = sign1(harness_sk, HARNESS_KID, claims,
                      "application/aee-statement+cbor", agent_cred_payload)
agent_cred_digest = statement_digest(agent_cred_ss)

# ------------------------------------------------- 2. Policy pack / config
pack_bytes = b'{"pack":"example-deployment-pack","v":"1.0.0"}'
pack_digest = digest(pack_bytes)
parent_pack_digest = digest(b'{"pack":"example-sector-pack","v":"2.1.0"}')

entries = [
    ["SYSTEM_PROMPT", digest(b"You are a billing assistant.\n"), 1],
    ["INSTRUCTIONS.md", digest(b"# Instructions\nNever email externally.\n"), 2],
    ["tools/send_invoice.json", digest(b'{"name":"send_invoice"}'), 6],
]
entries.sort(key=lambda e: e[0].encode())
config_digest = digest(enc(entries))

# ------------------------------------------------- 3. Execution Receipts
GENESIS = b"\x00" * 32
T0 = 1790001000000  # milliseconds

def record(seq, prev, rtype, decision, task_seq, ts, parent=None, **opt):
    r = {
        1: 5, 2: seq, 3: prev, 4: rtype,
        6: decision, 7: pack_digest, 8: config_digest,
        9: AGENT_ID, 10: {1: 1, 2: principal_hash},
        11: task_seq, 14: ts,
    }
    if parent is not None:
        r[5] = parent
    r.update(opt)
    return r

recs = []
r0 = record(0, GENESIS, 1, 1, 0, T0)                       # task_start
h0 = hashlib.sha256(enc(r0)).digest()
r1 = record(1, h0, 3, 1, 0, T0 + 120)
r1[18] = 1                                                  # decision point: model
r1[16] = "example-model-2026-06"
r1[12] = digest(b"<prompt bytes>")
r1[13] = digest(b"<completion bytes>")
h1 = hashlib.sha256(enc(r1)).digest()
r2 = record(2, h1, 4, 3, 0, T0 + 350, parent=1)            # tool_call, confirm
r2[18] = 2
r2[16] = "send_invoice"
r2[12] = digest(b'{"to":"ap@customer.example","amount":"1200.00"}')
r2[17] = "api.customer.example"
# per-call agent signature (AIP-style): COSE_Sign1, detached payload = record bytes
r2_core = enc(r2)
# The agent signature is computed over the record WITHOUT key 15 (see spec).
agent_sig_structure = ["Signature1", enc({1: EDDSA, 3: "application/aee-statement+cbor", 4: AGENT_KID, 15: {1: AGENT_ID, 2: AGENT_ID}}), b"", r2_core]
agent_sig = agent_sk.sign(enc(agent_sig_structure)).signature
r2[15] = enc(cbor2.CBORTag(18, [enc({1: EDDSA, 3: "application/aee-statement+cbor", 4: AGENT_KID, 15: {1: AGENT_ID, 2: AGENT_ID}}), {}, None, agent_sig]))
h2 = hashlib.sha256(enc(r2)).digest()

# seq 3: the allow outcome of the confirm at seq 2, a call to a Serving Party
TOKEN = b"<delegation token octets>"
PRINCIPAL_LINK = hashlib.sha256(TOKEN).digest()
TXN = "txn-0001"
# call_digest (key 29), HTTP binding: SHA-256 over the deterministic CBOR
# encoding of [method, request-target, content-digest]. Scheme and authority
# are excluded. Caller and Serving Party compute it over the same request.
CALL_CONTENT = b"<invoice request bytes>"
CALL_DIGEST = digest(enc(["POST", "/invoices", hashlib.sha256(CALL_CONTENT).digest()]))
r3 = record(3, h2, 4, 1, 0, T0 + 9000, parent=1)
r3[18] = 2
r3[16] = "send_invoice"
r3[12] = r2[12]
r3[17] = "api.customer.example"
r3[19] = 2                       # confirm_seq
r3[23] = [AGENT_ID]              # actor_chain
r3[24] = PRINCIPAL_LINK
r3[25] = TXN
r3[29] = CALL_DIGEST             # call_digest
h3 = hashlib.sha256(enc(r3)).digest()

# ------------------------------------------------- Serving Party chain
serving_cred = {
    1: 10,
    2: SERVICE_ID,
    3: {1: OKP, 3: EDDSA, -1: ED25519, -2: serving_pk},
    4: {1: 2, 2: "customer.example"},
    5: {1: NBF, 2: EXP},
    7: ["api.customer.example"],   # hosts
}
serving_cred_ss = sign1(serving_sk, SERVING_KID,
                        {1: SERVING_ISS, 2: SERVICE_ID, "aee_type": 10},
                        "application/aee-statement+cbor", enc(serving_cred))
serving_cred_digest = statement_digest(serving_cred_ss)
serving_pack = digest(b'{"pack":"example-serving-pack","v":"1.0.0"}')
serving_entries = [["openapi.json", digest(b'{"openapi":"3.1.0"}'), 6]]
serving_config = digest(enc(serving_entries))
serving_pepper = b"serving-pepper-0001"
a0 = {
    1: 5, 2: 0, 3: GENESIS, 4: 7, 6: 1,
    7: serving_pack, 8: serving_config,
    9: SERVICE_ID,
    10: {1: 1, 2: hashlib.sha256(serving_pepper + b"user:alice@example.com").digest()},
    11: 0,
    12: r2[12],
    14: T0 + 9050,
    16: "POST /invoices",
    18: 4,
    20: AGENT_ID,
    21: {1: HARNESS_ISS, 2: 3, 3: h3},
    22: {3: (T0 + 9040) // 1000, 4: 0, 5: registration_digest,
         6: digest(TOKEN)},
    23: [AGENT_ID],
    24: PRINCIPAL_LINK,
    25: TXN,
    29: CALL_DIGEST,               # computed by the Serving Party itself
}
ha0 = hashlib.sha256(enc(a0)).digest()

# Epoch root over record hashes h0..h2 (RFC 9162 Merkle tree hash)
def mth(leaves):
    if len(leaves) == 1:
        return hashlib.sha256(b"\x00" + leaves[0]).digest()
    k = 1
    while k * 2 < len(leaves):
        k *= 2
    return hashlib.sha256(b"\x01" + mth(leaves[:k]) + mth(leaves[k:])).digest()

epoch = {1: 6, 2: AGENT_ID, 3: 0, 4: 2, 5: GENESIS, 6: h2, 7: mth([h0, h1, h2]), 8: 3}
epoch_ss = sign1(harness_sk, HARNESS_KID, {1: HARNESS_ISS, 2: AGENT_ID, "aee_type": 6},
                 "application/aee-statement+cbor", enc(epoch))
r2_ss = sign1(harness_sk, HARNESS_KID, {1: HARNESS_ISS, 2: AGENT_ID, "aee_type": 5},
              "application/aee-statement+cbor", enc(r2))

emit("A.1 Keys", {"harness_sk_seed": bytes.fromhex("11"*32), "harness_pk": harness_pk,
                  "agent_sk_seed": bytes.fromhex("22"*32), "agent_pk": agent_pk,
                  "register_sk_seed": bytes.fromhex("33"*32), "register_pk": register_pk,
                  "serving_sk_seed": bytes.fromhex("44"*32), "serving_pk": serving_pk})
emit("A.2 Agent Registration Statement payload", registration)
emit("A.2 Agent Registration Statement digest", registration_digest)
emit("A.2 Agent Registration Signed Statement", registration_ss)
emit("A.2 Agent Credential Statement payload", agent_cred)
emit("A.2 Agent Credential Statement digest", agent_cred_digest)
emit("A.2 Agent Credential Signed Statement", agent_cred_ss)
emit("A.3 Configuration Integrity entries and digest", {"entries": entries, "config_digest": config_digest})
emit("A.4 Execution Receipt seq 0 (task_start)", r0)
emit("A.4 record-hash(0)", h0)
emit("A.4 Execution Receipt seq 1 (inference)", r1)
emit("A.4 record-hash(1)", h1)
emit("A.4 Execution Receipt seq 2 (tool_call, confirm, parent_seq=1)", r2)
emit("A.4 record-hash(2)", h2)
emit("A.4 Execution Receipt seq 2 Signed Statement", r2_ss)
emit("A.4 Execution Receipt seq 3 (tool_call, allow outcome of seq 2)", r3)
emit("A.4 record-hash(3)", h3)
emit("A.5 Execution Epoch Statement", epoch)
emit("A.5 Execution Epoch Signed Statement", epoch_ss)
emit("A.4 call_digest (POST /invoices)", CALL_DIGEST)
emit("A.6 Serving Party Credential Statement payload", serving_cred)
emit("A.6 Serving Party Credential Signed Statement", serving_cred_ss)
emit("A.6 Serving Party Credential Statement digest", serving_cred_digest)
emit("A.6 Serving Party configuration entries and digest", {"entries": serving_entries, "config_digest": serving_config})
emit("A.6 Admission receipt seq 0", a0)
emit("A.6 record-hash(admission 0)", ha0)

# ------------------------------------------------- 7. Revocation Statement
# The Issuer of the Agent Credential revokes it after a key compromise.
# subject_digest is the statement digest of the revoked statement, and sub
# repeats the sub of the revoked statement (Identifiers section).
REVOKED_AT = NBF + 86400  # one day into the credential's validity
revocation = {
    1: 8,                       # aee-type = revocation
    2: agent_cred_digest,       # subject_digest
    3: 1,                       # reason_code: key-compromise
    4: REVOKED_AT,              # iat
    5: "agent key compromised",  # reason
}
revocation_payload = enc(revocation)
revocation_ss = sign1(harness_sk, HARNESS_KID,
                      {1: HARNESS_ISS, 2: AGENT_ID, "aee_type": 8},
                      "application/aee-statement+cbor", revocation_payload)
revocation_digest = statement_digest(revocation_ss)

emit("Revocation Statement payload (revokes the Agent Credential)", revocation)
emit("Revocation Statement digest", revocation_digest)
emit("Revocation Signed Statement", revocation_ss)

# ------------------------------------------------- sanity: verify signatures
from nacl.signing import VerifyKey
def verify(ss, pk):
    phdr_b, _, payload, sig = ss.value
    VerifyKey(pk).verify(enc(["Signature1", phdr_b, b"", payload]), sig)
verify(agent_cred_ss, harness_pk); verify(r2_ss, harness_pk); verify(epoch_ss, harness_pk)
verify(registration_ss, register_pk)
verify(revocation_ss, harness_pk)
assert revocation[2] == agent_cred_digest
# a Receipt in the unprotected header leaves the statement digest unchanged;
# the protected header is covered
_p, _u, _pl, _sg = agent_cred_ss.value
assert statement_digest(cbor2.CBORTag(18, [_p, {394: [b"receipt"]}, _pl, _sg])) == agent_cred_digest
assert statement_digest(sign1(register_sk, REGISTER_KID, {1: REGISTER_ISS, 2: LOGICAL_ID, "aee_type": 9},
                              "application/aee-statement+cbor", registration_payload)) == registration_digest
assert statement_digest(sign1(harness_sk, HARNESS_KID, {1: HARNESS_ISS, 2: LOGICAL_ID, "aee_type": 9},
                              "application/aee-statement+cbor", registration_payload)) != registration_digest
VerifyKey(agent_pk).verify(enc(agent_sig_structure), agent_sig)
assert hashlib.sha256(enc(r1)).digest() == h1 and r1[3] == h0 and r2[3] == h1

# The digest is over the bytes as registered. The Agent Credential with its tag 18
# written in a longer head (d9 0012 for d2) decodes to the same value and its
# signature verifies, but its statement digest differs: a verifier must not
# decode and re-encode before hashing.
canonical_bytes = enc(agent_cred_ss)
assert canonical_bytes[0] == 0xD2
reencoded = b"\xd9\x00\x12" + canonical_bytes[1:]
assert cbor2.loads(reencoded) == cbor2.loads(canonical_bytes)
verify(cbor2.loads(reencoded), harness_pk)
reencoded_digest = statement_digest_bytes(reencoded)
assert reencoded_digest == digest(reencoded)          # its unprotected header is already empty
assert reencoded_digest != agent_cred_digest
out.append("--- Re-encoded Agent Credential Signed Statement (vectors/agent-credential-reencoded.cose)\n"
           "The Agent Credential Signed Statement with CBOR tag 18 as d9 0012 in place of d2.\n"
           "It decodes to the same value and its signature verifies.\n"
           f"Statement digest as registered: {reencoded_digest[1].hex()}\n"
           f"Statement digest of the d2 form: {agent_cred_digest[1].hex()}\n")

text = "\n".join(out)
open("vectors.txt", "w").write(text)
open("agent-credential.cose", "wb").write(enc(agent_cred_ss))
open("execution-receipt-2.cose", "wb").write(enc(r2_ss))
open("execution-epoch.cose", "wb").write(enc(epoch_ss))
open("agent-registration.cose", "wb").write(enc(registration_ss))
open("agent-credential-reencoded.cose", "wb").write(reencoded)
open("agent-credential-revocation.cose", "wb").write(enc(revocation_ss))
open("serving-party-credential.cose", "wb").write(enc(serving_cred_ss))
print(text)
print("hex sizes:", len(enc(agent_cred_ss)), len(enc(r2_ss)), len(enc(epoch_ss)))
