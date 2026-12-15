#!/usr/bin/env python3
"""A complete Bundle vector for draft-thaha-scitt-agent-execution-evidence-04,
with passing and failing cases for the verification steps.

Run: uv run --with cbor2 --with pynacl python test_bundle.py
Writes complete-bundle.cbor next to this file.

ponytail: a test verifier, not a product. Steps 1-14 cover only what this
Bundle uses; sub-agents, admission, delegation status and Linked Verification
(steps 15-17) are refused, never passed over. Payload well-formedness (step 3)
is limited to deterministic encoding, not full CDDL.
"""
import contextlib
import copy
import hashlib
import io
import os
import pathlib
import runpy
import tempfile
import zlib
from collections.abc import Mapping

import cbor2
from nacl.signing import SigningKey, VerifyKey

HERE = pathlib.Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as d, contextlib.chdir(d), \
        contextlib.redirect_stdout(io.StringIO()):
    V = runpy.run_path(str(HERE / "make_vectors.py"))  # reuses the -04 records

enc, digest, mth, sign1 = V["enc"], V["digest"], V["mth"], V["sign1"]
statement_digest = V["statement_digest"]
H = lambda b: hashlib.sha256(b).digest()
CT = "application/aee-statement+cbor"
NBF, EXP, T0 = V["NBF"], V["EXP"], V["T0"]
S0 = T0 // 1000


def key(byte):
    return SigningKey(bytes([byte]) * 32)


ts_sk, assessor_sk, sa_sk = key(0x55), key(0x66), key(0x77)
HARNESS, REGISTER = V["HARNESS_ISS"], V["REGISTER_ISS"]
ASSESSOR, SA = "https://assessor.example", "https://supervisor.example"
TS_ISS, STATUS_URI = "https://ts.example", SA + "/status/1"
ISSUER_SK = {HARNESS: V["harness_sk"], REGISTER: V["register_sk"], ASSESSOR: assessor_sk,
             SA: sa_sk}


def statement(iss, sub, payload):
    sk = ISSUER_SK[iss]
    return sign1(sk, H(bytes(sk.verify_key))[:8],
                 {1: iss, 2: sub, "aee_type": payload[1]}, CT, enc(payload))


# ------------------------------------------------------------ statements
AGENT = V["AGENT_ID"]
cred, reg = V["agent_cred"], V["registration"]
parent_pack = {1: 2, 2: "example-sector-pack", 3: "2.1.0", 4: V["parent_pack_digest"], 6: 2}
pack = {1: 2, 2: "example-deployment-pack", 3: "1.0.0", 4: V["pack_digest"],
        5: V["parent_pack_digest"], 6: 4}
config = {1: 3, 2: AGENT, 3: V["entries"], 4: V["config_digest"], 5: 1, 6: S0 - 100}

r0, r1, r2, r3 = V["r0"], V["r1"], V["r2"], V["r3"]
r4 = V["record"](4, V["h3"], 2, 1, 0, T0 + 9500)  # task_end
RECS = [r0, r1, r2, r3, r4]
h = [H(enc(r)) for r in RECS]
epoch1 = V["epoch"]
epoch2 = {1: 6, 2: AGENT, 3: 3, 4: 4, 5: h[2], 6: h[4], 7: mth(h[3:]), 8: 2}

PERIOD_END, REVIEW = S0 - 1000, 86400
assurance = {
    1: 7, 2: ASSESSOR, 3: V["agent_cred_digest"], 4: V["pack_digest"], 5: V["config_digest"],
    6: ASSESSOR + "/suite", 7: "1.0", 8: 1, 10: {1: NBF, 2: EXP},
    11: {"status_list": {"idx": 0, "uri": STATUS_URI}}, 12: 4,
    13: {1: reg[5], 2: digest(b"models"), 3: digest(b"tools"), 4: 2, 5: "billing",
         6: ["send invoices"], 7: ["accounts payable"], 8: digest(b"data"),
         9: digest(b"permissions"), 10: digest(b"delegation")},
    14: {1: SA + "/scheme", 2: "high", 3: True, 4: digest(b"risk")},
    15: {1: PERIOD_END - REVIEW, 2: PERIOD_END, 3: REVIEW, 4: [1, 2, 3], 5: digest(b"monitoring"),
         6: 0, 7: 1},
    16: V["LOGICAL_ID"], 17: digest(b"independence"),
}


def status_token(value, sk=sa_sk):
    prot = enc({1: -8, 16: "application/statuslist+cwt"})
    body = enc({1: SA, 2: STATUS_URI, 6: S0,
                65533: {"bits": 2, "lst": zlib.compress(bytes([value]))}})
    sig = sk.sign(enc(["Signature1", prot, b"", body])).signature
    return enc(cbor2.CBORTag(18, [prot, {}, body, sig]))


# ------------------------------------------------- Transparency Service
def path(i, leaves):
    """RFC 9162 Section 2.1.3.1."""
    if len(leaves) == 1:
        return []
    k = 1
    while k * 2 < len(leaves):
        k *= 2
    if i < k:
        return path(i, leaves[:k]) + [mth(leaves[k:])]
    return path(i - k, leaves[k:]) + [mth(leaves[:k])]


def root_from_path(entry, index, size, proof):
    """RFC 9162 Section 2.1.3.2. None if the proof does not fit."""
    if not 0 <= index < size:
        return None
    fn, sn, r = index, size - 1, H(b"\x00" + entry)
    for p in proof:
        if sn == 0:
            return None
        if fn & 1 or fn == sn:
            r = H(b"\x01" + p + r)
            while not fn & 1 and fn:
                fn >>= 1
                sn >>= 1
        else:
            r = H(b"\x01" + r + p)
        fn >>= 1
        sn >>= 1
    return r if sn == 0 else None


# name -> (signed statement, time of registration in seconds, or None for no iat)
def default_log():
    return [
        ("registration", statement(REGISTER, V["LOGICAL_ID"], reg), NBF),
        ("credential", statement(HARNESS, AGENT, cred), NBF + 1),
        ("parent_pack", statement(HARNESS, "example-sector-pack", parent_pack), NBF + 2),
        ("pack", statement(HARNESS, "example-deployment-pack", pack), NBF + 3),
        ("config", statement(HARNESS, AGENT, config), S0 - 100),
        ("assurance", statement(ASSESSOR, V["LOGICAL_ID"], assurance), S0 - 50),
        ("epoch1", statement(HARNESS, AGENT, epoch1), S0 + 1),
        ("epoch2", statement(HARNESS, AGENT, epoch2), S0 + 10),
    ]


def build(log=None, seqs=range(5), status=0):
    """Register the log, return (bundle map, out-of-band signed checkpoint)."""
    log = log or default_log()
    leaves = [enc(ss) for _, ss, _ in log]
    statements = []
    for i, (_, ss, when) in enumerate(log):
        claims = {1: TS_ISS, 2: ss.value[0] and cbor2.loads(ss.value[0])[15][2]}
        if when is not None:
            claims[6] = when
        prot = enc({1: -8, 4: b"ts", 395: 1, 15: claims})
        sig = ts_sk.sign(enc(["Signature1", prot, b"", mth(leaves[:i + 1])])).signature
        proof = enc([i + 1, i, path(i, leaves[:i + 1])])
        receipt = enc(cbor2.CBORTag(18, [prot, {396: {-1: [proof]}}, None, sig]))
        phdr, _, payload, isig = ss.value
        statements.append(cbor2.CBORTag(18, [phdr, {394: [receipt]}, payload, isig]))
    bundle = {1: statements, 2: [RECS[s] for s in seqs], 4: [status_token(status)]}
    proofs = {}
    for ep in (epoch1, epoch2):
        sealed = h[ep[3]:ep[4] + 1]
        if not set(range(ep[3], ep[4] + 1)) <= set(seqs):
            for s in set(seqs) & set(range(ep[3], ep[4] + 1)):
                proofs[s] = [len(sealed), s - ep[3], path(s - ep[3], sealed)]
    if proofs:
        bundle[3] = proofs
    # Signed (tree size, root) plus inclusion proofs against it. The draft
    # defines no checkpoint format; this one exists only for the test.
    body = enc([len(leaves), mth(leaves)])
    checkpoint = {"body": body, "sig": ts_sk.sign(body).signature,
                  "proofs": {H(e): (i, path(i, leaves)) for i, e in enumerate(leaves)}}
    return bundle, checkpoint


# --------------------------------------------------------------- verifier
class Fail(Exception):
    def __init__(self, step, code):
        super().__init__(step, code)
        self.step, self.code = step, code


def need(ok, step, code):
    if not ok:
        raise Fail(step, code)


def signed_by(pk, prot, payload, sig):
    try:
        VerifyKey(pk).verify(enc(["Signature1", prot, b"", payload]), sig)
        return True
    except Exception:
        return False


ANCHORS = {i: bytes(sk.verify_key) for i, sk in ISSUER_SK.items()}
TS_PK, SA_PK = bytes(ts_sk.verify_key), bytes(sa_sk.verify_key)


def verify(data, policy=None, checkpoint=None):
    p = {"skew": 0, "delay": 0, "accept_uncurrent": False, "accept_unprecedence": False,
         "assurance": True, **(policy or {})}
    uncurrent, notes = set(), []
    B = cbor2.loads(data)

    # step 1
    S = []
    for tagged in B[1]:
        prot, unprot, payload, isig = tagged.value
        receipts = unprot.get(394)
        need(receipts, 1, "E_RECEIPT_SIG")
        entry = enc(cbor2.CBORTag(18, [prot, {}, payload, isig]))
        times = []
        for raw in receipts:
            rprot, runprot, rpayload, rsig = cbor2.loads(raw).value
            rh = cbor2.loads(rprot)
            need(rh.get(395) == 1 and rpayload is None, 1, "E_RECEIPT_SIG")
            vdp = runprot.get(396)
            proofs = vdp.get(-1) if isinstance(vdp, Mapping) else None
            need(isinstance(proofs, (list, tuple)) and proofs, 1, "E_RECEIPT_SIG")
            for pr in proofs:
                size, index, proof = cbor2.loads(pr)
                need(isinstance(proof, (list, tuple)), 1, "E_RECEIPT_SIG")
                root = root_from_path(entry, index, size, proof)
                need(root and signed_by(TS_PK, rprot, root, rsig), 1, "E_RECEIPT_SIG")
            if 6 in rh.get(15, {}):
                times.append(rh[15][6])
        S.append({"prot": prot, "h": cbor2.loads(prot), "payload": payload, "sig": isig,
                  "entry": entry, "times": times})
    # steps 2 and 3
    for s in S:
        iss = s["h"][15][1]
        need(iss in ANCHORS and signed_by(ANCHORS[iss], s["prot"], s["payload"], s["sig"]),
             2, "E_ISSUER_SIG")
    for s in S:
        m = s["m"] = cbor2.loads(s["payload"])
        need(s["h"][15]["aee_type"] == m[1] and s["h"][3] == CT and enc(m) == s["payload"],
             3, "E_TYPE_MISMATCH")
        s["iss"], s["digest"] = s["h"][15][1], digest(s["entry"])  # statement digest

    of = lambda t: [s for s in S if s["m"][1] == t]
    R = B[2]
    rh_ = {r[2]: H(enc(r)) for r in R}
    need(not any(27 in r or r[4] == 7 or 4 in r[10] for r in R), 15, "E_NOT_IMPLEMENTED")

    # step 7 covering checks, needed before any epoch TS time is used
    epochs = sorted(of(6), key=lambda s: s["m"][3])

    def covering(seq):
        return [s for s in epochs if s["m"][3] <= seq <= s["m"][4]]

    def check_cover(r, s):
        e, seq = s["m"], r[2]
        need(e[8] == e[4] - e[3] + 1, 7, "E_EPOCH_ROOT")
        whole = range(e[3], e[4] + 1)
        if all(q in rh_ for q in whole):
            need(mth([rh_[q] for q in whole]) == e[7], 7, "E_EPOCH_ROOT")
            return
        need(seq in B.get(3, {}), 7, "E_EPOCH_ROOT")
        size, index, proof = B[3][seq]
        need(size == e[8] and index == seq - e[3], 7, "E_EPOCH_ROOT")
        need(root_from_path(rh_[seq], index, size, proof) == e[7], 7, "E_EPOCH_ROOT")

    def ts_time(r):
        times = []
        for s in of(5):
            if s["m"] == r:
                times += s["times"]
        for s in covering(r[2]):
            check_cover(r, s)
            times += s["times"]
        return min(times, default=None)

    def current(r, end, step, code, why=None):
        """end: end of the validity window, seconds."""
        t = ts_time(r)
        if t is not None:
            t = int(t)  # a fractional iat is floored, as ts is
            need(r[14] // 1000 <= t + p["skew"], step, code)
            if t < end + p["delay"]:
                return
        need(p["accept_uncurrent"], step, why or code)
        uncurrent.add(r[2])

    # step 4
    creds = [s for s in of(1) + of(10) if s["iss"] == HARNESS and R[0][9] in
             [ri[1] for ri in s["m"].get(11, [])] + [s["m"][2]]]
    need(len(creds) == 1, 4, "E_CREDENTIAL")
    c = creds[0]["m"]
    revoked = {(s["iss"], bytes(s["m"][2][1])) for s in of(8)}
    need((creds[0]["iss"], creds[0]["digest"][1]) not in revoked, 4, "E_CREDENTIAL")
    regs = [s for s in of(9) if s["digest"] == c[13]]
    need(len(regs) == 1 and regs[0]["iss"] == REGISTER, 4, "E_REGISTRATION")
    g = regs[0]["m"]
    need(g[2] == c[9] and g[3] == c[10] and g[2].startswith(
        "did:web:" + REGISTER.split("//")[1] + ":") and 8 not in g
        and (REGISTER, regs[0]["digest"][1]) not in revoked, 4, "E_REGISTRATION")
    for r in R:
        need(g[7][1] * 1000 <= r[14] < g[7][2] * 1000, 4, "E_REGISTRATION")
        current(r, g[7][2], 4, "E_REGISTRATION")
    # step 5
    for r in R:
        ris = [ri for ri in c[11] if ri[1] == r[9] and ri[4] * 1000 <= r[14] < ri[5] * 1000]
        need(ris, 5, "E_RUNTIME_IDENTITY")
        current(r, max(ri[5] for ri in ris), 5, "E_RUNTIME_IDENTITY")
    # step 6
    for i, r in enumerate(R):
        if i:
            need(r[2] == R[i - 1][2] + 1, 6, "E_CHAIN_GAP")
            need(r[3] == H(enc(R[i - 1])), 6, "E_CHAIN_HASH")
        else:
            starts = [s for s in epochs if s["m"][3] == r[2]]
            need(r[2] == 0 or starts, 6, "E_CHAIN_GAP")
            need(r[3] == (bytes(32) if r[2] == 0 else starts[0]["m"][5]), 6, "E_CHAIN_HASH")
    # step 7
    for r in R:
        own = any(s["m"] == r for s in of(5))
        need(own or covering(r[2]), 7, "E_EPOCH_ROOT")
        for s in covering(r[2]):
            check_cover(r, s)
    for a, b in zip(epochs, epochs[1:]):
        if a["m"][4] + 1 == b["m"][3]:
            need(b["m"][5] == a["m"][6], 7, "E_EPOCH_ROOT")
    # step 8
    by = {r[2]: r for r in R}
    outcomes, results = set(), set()
    for r in R:
        if 5 in r:
            need(r[5] < r[2] and r[5] in by, 8, "E_PARENT_SEQ")
            want = {4: 3, 5: 4}.get(r[4])
            need(want is None or by[r[5]][4] == want, 8, "E_PARENT_TYPE")
            if r[4] == 5:
                need(r[5] not in results, 8, "E_PARENT_TYPE")
                results.add(r[5])
        if 19 in r:
            q = by.get(r[19])
            need(q and q[2] < r[2] and q[6] == 3 and r[19] not in outcomes and r[6] in (1, 2)
                 and all(q.get(k) == r.get(k) for k in (5, 16, 12, 11)), 8, "E_TASK")
            outcomes.add(r[19])
        if r[11] in by:
            start = by[r[11]]
            ended = any(x[4] == 2 and x[11] == r[11] and x[2] < r[2] for x in R)
            need(start[4] == 1 and start[6] == 1 and start[10] == r[10] and not ended,
                 8, "E_TASK")
    for q in R:
        if q[6] == 3 and q[2] not in outcomes:
            need(not any(x[11] == q[11] and (x[4] == 2 or x.get(5) == q[2]) for x in R),
                 8, "E_TASK")
    # step 9
    for i, r in enumerate(R):
        need(c[7][1] * 1000 <= r[14] < c[7][2] * 1000
             and (not i or r[14] >= R[i - 1][14]), 9, "E_KEY_CURRENCY")
        current(r, c[7][2], 9, "E_KEY_CURRENCY")
    # step 10
    for r in R:
        if 15 in r:
            prot, _, payload, sig = cbor2.loads(r[15]).value
            body = enc({k: v for k, v in r.items() if k != 15})
            need(payload is None and signed_by(c[3][-2], prot, body, sig), 10, "E_AGENT_SIG")
    # step 11
    for pd in {r[7][1] for r in R}:
        at, layer = pd, 99
        while at is not None:
            found = [s for s in of(2) if s["m"][4][1] == at]
            need(found, 11, "E_POLICY_UNREGISTERED")
            m = found[0]["m"]
            need(m[6] < layer, 11, "E_POLICY_LINEAGE")
            layer, at = m[6], m[5][1] if 5 in m else None
    # step 12
    cp = None
    if checkpoint:
        try:
            VerifyKey(TS_PK).verify(checkpoint["body"], checkpoint["sig"])
            cp = cbor2.loads(checkpoint["body"])
        except Exception:
            pass

    def signed_index(s):
        found = cp and checkpoint["proofs"].get(H(s["entry"]))
        if found and root_from_path(s["entry"], found[0], cp[0], found[1]) == cp[1]:
            return found[0]

    precedence = True
    for r in R:
        cfgs = [s for s in of(3) if s["m"][4] == r[8]]
        need(cfgs and digest(enc(cfgs[0]["m"][3])) == r[8], 12, "E_CONFIG_UNREGISTERED")
        later = covering(r[2]) + [s for s in of(5) if s["m"] == r]
        a, b = signed_index(cfgs[0]), [signed_index(s) for s in later]
        if a is None or None in b:
            need(p["accept_unprecedence"], 12, "E_CONFIG_PRECEDENCE")
            precedence = False
        else:
            need(a < min(b), 12, "E_CONFIG_PRECEDENCE")
    if not precedence:
        notes.append("precedence not established")
    # steps 13 and 14
    if p["assurance"]:
        for r in R:
            ok = [s for s in of(7) if s["m"][3] == creds[0]["digest"] and s["m"][4] == r[7]
                  and s["m"][5] == r[8]]
            need(ok, 13, "E_ASSURANCE_BINDING")
            a = ok[0]["m"]
            need(a[2] == ok[0]["iss"] == ASSESSOR and a[6] == ASSESSOR + "/suite" and a[8] == 1
                 and a[16] == c[9] and a[10][1] * 1000 <= r[14] < a[10][2] * 1000,
                 13, "E_ASSURANCE_BINDING")
            need(a[13][5] == "billing" and a[13][1] == g[5], 13, "E_SCOPE_MISMATCH")
            need(a[12] < 3 or (17 in a and a[2] != g[3][2]), 13, "E_ASSURANCE_BINDING")
            if 15 in a:
                need(a[15][7] == 1, 13, "E_ASSURANCE_BINDING")
            current(r, a[10][2], 13, "E_ASSURANCE_BINDING")
            if a[14][3]:
                mon = a.get(15)
                need(a[12] == 4 and mon and {1, 2, 3} <= set(mon[4]),
                     13, "E_ASSURANCE_BINDING")
                need(r[14] // 1000 - mon[2] <= mon[3], 13, "E_MONITORING_STALE")
                current(r, mon[2] + mon[3], 13, "E_MONITORING_STALE")
            # step 14
            need((ok[0]["iss"], ok[0]["digest"][1]) not in revoked
                 and not any(i == SA and d_ == ok[0]["digest"][1] for i, d_ in revoked),
                 14, "E_ASSURANCE_STATUS")
            if 11 in a:
                ref, good = a[11]["status_list"], False
                for tok in B.get(4, []):
                    prot, _, body, sig = cbor2.loads(tok).value
                    t = cbor2.loads(body)
                    if t[2] == ref["uri"] and t[1] == SA and 6 in t \
                            and signed_by(SA_PK, prot, body, sig):
                        bits = t[65533]["bits"]
                        byte = zlib.decompress(t[65533]["lst"])[ref["idx"] * bits // 8]
                        good = (byte >> (ref["idx"] * bits % 8)) & ((1 << bits) - 1) == 0
                need(good, 14, "E_ASSURANCE_STATUS")
    need(not of(5) or all(any(s["m"] == r for r in R) for s in of(5)), 18, "E_NOT_IMPLEMENTED")

    notes.append(f"TS clock-skew allowance {p['skew']}s, registration delay {p['delay']}s")
    if uncurrent:
        notes.append(f"currency not established for seq {sorted(uncurrent)}")
    return notes


# ------------------------------------------------------------------ cases
def relog(**changes):
    """Default log with registration times replaced: name=seconds or None."""
    return [(n, ss, changes.get(n, when)) for n, ss, when in default_log()]


def replace(name, ss):
    return [(n, ss if n == name else old, w) for n, old, w in default_log()]


def move(name, after):
    log = default_log()
    item = next(x for x in log if x[0] == name)
    log.remove(item)
    log.insert(next(i for i, x in enumerate(log) if x[0] == after) + 1, item)
    return log


def edit(bundle, fn):
    b = cbor2.loads(enc(bundle))  # CBORTag cannot be deep-copied
    fn(b)
    return b


def run(bundle, cp, policy=None):
    try:
        return "PASS", verify(enc(bundle), policy, cp)
    except Fail as f:
        return (f.step, f.code), []


def with_cred(**kw):
    """Statements whose windows are checked, with one window end moved."""
    c2 = copy.deepcopy(cred)
    if "runtime_until" in kw:
        c2[11][0][5] = kw["runtime_until"]
    cs2 = statement(HARNESS, AGENT, c2)
    a2 = {**assurance, 3: statement_digest(cs2)}
    log = replace("credential", cs2)
    return [(n, statement(ASSESSOR, V["LOGICAL_ID"], a2) if n == "assurance" else ss, w)
            for n, ss, w in log]


def with_assurance(**kw):
    a2 = copy.deepcopy(assurance)
    if "exp" in kw:
        a2[10][2] = kw["exp"]
    if "period_end" in kw:
        a2[15][2] = kw["period_end"]
    return replace("assurance", statement(ASSESSOR, V["LOGICAL_ID"], a2))


LAX = {"accept_uncurrent": True}


def cases():
    full, cp = build()
    yield "complete Bundle", full, cp, None, "PASS", "TS clock-skew"

    # step 1
    no_rcpt = edit(full, lambda b: b[1].__setitem__(0, cbor2.CBORTag(
        18, [b[1][0].value[0], {}, *b[1][0].value[2:]])))
    yield "statement with no Receipt", no_rcpt, cp, None, (1, "E_RECEIPT_SIG"), None

    def empty_proofs(b):
        # Keep the Agent Credential Receipt. Empty only its outer proof list.
        prot, unprot, payload, sig = b[1][1].value
        rp, ru, body, rsig = cbor2.loads(unprot[394][0]).value
        ru = {**ru, 396: {**ru[396], -1: []}}
        receipt = enc(cbor2.CBORTag(18, [rp, ru, body, rsig]))
        b[1][1] = cbor2.CBORTag(18, [prot, {**unprot, 394: [receipt]}, payload, sig])
    yield "Receipt with empty inclusion-proof list", edit(full, empty_proofs), cp, None, \
        (1, "E_RECEIPT_SIG"), None

    def byte_string_path(b):
        # The first Receipt has one proof. Change only its empty path from [] to h''.
        prot, unprot, payload, sig = b[1][0].value
        rp, ru, body, rsig = cbor2.loads(unprot[394][0]).value
        assert tuple(ru[396][-1]) == (enc([1, 0, []]),)
        proof = enc([1, 0, b""])
        ru = {**ru, 396: {**ru[396], -1: [proof]}}
        receipt = enc(cbor2.CBORTag(18, [rp, ru, body, rsig]))
        b[1][0] = cbor2.CBORTag(18, [prot, {**unprot, 394: [receipt]}, payload, sig])
    yield "Receipt with byte string instead of path array", edit(full, byte_string_path), cp, None, \
        (1, "E_RECEIPT_SIG"), None

    def bad_receipt(b):
        prot, unprot, payload, sig = b[1][3].value
        raw = bytearray(unprot[394][0])
        raw[-1] ^= 1
        b[1][3] = cbor2.CBORTag(18, [prot, {394: [bytes(raw)]}, payload, sig])
    yield "Receipt signature altered", edit(full, bad_receipt), cp, None, \
        (1, "E_RECEIPT_SIG"), None

    # step 7: a partial epoch, then the unsigned path values altered
    part, pcp = build(seqs=range(2))
    yield "partial epoch with inclusion paths", part, pcp, None, "PASS", None
    for label, i, delta in (("tree-size", 0, 1), ("leaf-index", 1, 1)):
        bad = edit(part, lambda b: b[3][1].__setitem__(i, b[3][1][i] + delta))
        yield f"partial epoch, {label} altered", bad, pcp, None, (7, "E_EPOCH_ROOT"), None
    short = {**epoch1, 8: 4}
    b, c_ = build(replace("epoch1", statement(HARNESS, AGENT, short)))
    # reached first through the epoch's TS time, so reported before step 4 ends
    yield "epoch count wrong", b, c_, None, (7, "E_EPOCH_ROOT"), None

    # currency (steps 4, 5, 9, 13): TS time missing
    b, c_ = build(relog(epoch1=None, epoch2=None))
    yield "no TS time, strict policy", b, c_, None, (4, "E_REGISTRATION"), None
    yield "no TS time, policy accepts", b, c_, LAX, "PASS", \
        "currency not established for seq [0, 1, 2, 3, 4]"

    # ts later than the TS time (back-dated registration or forward-dated ts)
    b, c_ = build(relog(epoch1=S0 - 5))
    yield "ts later than TS time", b, c_, None, (4, "E_REGISTRATION"), None
    yield "ts later than TS time, policy accepts unestablished", b, c_, LAX, \
        (4, "E_REGISTRATION"), None
    yield "ts later than TS time, within skew allowance", b, c_, {"skew": 10}, "PASS", \
        "allowance 10s"

    # TS registers in the same second as the call: iat is whole seconds
    b, c_ = build(relog(epoch1=S0, epoch2=S0 + 9))
    yield "registered in the same second as ts", b, c_, None, "PASS", None

    # time boundaries: epoch2 seals ts S0+9.000 (seq 3) and S0+9.500 (seq 4)
    b, c_ = build(relog(epoch1=S0, epoch2=S0 + 8))
    yield "iat one second before the second of ts", b, c_, None, (4, "E_REGISTRATION"), None
    b, c_ = build(relog(epoch1=S0, epoch2=S0 + 9.25))
    yield "fractional iat earlier than ts within the same second", b, c_, None, "PASS", None
    b, c_ = build([(n, ss, S0 + 9.999 if n == "epoch2" else w)
                   for n, ss, w in with_cred(runtime_until=S0 + 10)])
    yield "fractional iat just inside a window end", b, c_, None, "PASS", None

    # step 5: runtime identity window closed before the TS held the epoch
    b, c_ = build(with_cred(runtime_until=S0 + 10))
    yield "runtime identity window ended before TS time", b, c_, None, \
        (5, "E_RUNTIME_IDENTITY"), None
    yield "same, within delay allowance", b, c_, {"delay": 1}, "PASS", \
        "registration delay 1s"

    # step 9: epoch registered after the credential expired
    b, c_ = build(relog(epoch2=EXP))
    # the first runtime identity ends with the credential, so step 5 is first
    yield "epoch registered at credential exp", b, c_, None, (5, "E_RUNTIME_IDENTITY"), None
    c3 = copy.deepcopy(cred)
    c3[7][2] = S0 + 10
    cs3 = statement(HARNESS, AGENT, c3)
    a3 = {**assurance, 3: statement_digest(cs3)}
    log = [(n, {"credential": cs3,
                "assurance": statement(ASSESSOR, V["LOGICAL_ID"], a3)}.get(n, ss), w)
           for n, ss, w in default_log()]
    b, c_ = build(log)
    yield "credential expired before TS time", b, c_, None, (9, "E_KEY_CURRENCY"), None

    b, c_ = build(relog(epoch1=EXP, epoch2=EXP))
    yield "all epochs registered late, policy accepts", b, c_, LAX, "PASS", \
        "currency not established"

    # step 12
    yield "no signed checkpoint, strict", full, None, None, (12, "E_CONFIG_PRECEDENCE"), None
    yield "no signed checkpoint, policy accepts", full, None, \
        {"accept_unprecedence": True}, "PASS", "precedence not established"
    forged = {**cp, "sig": bytes(64)}
    yield "checkpoint signature bad", full, forged, None, (12, "E_CONFIG_PRECEDENCE"), None
    b, c_ = build(move("config", "epoch2"))
    yield "config registered after the epochs", b, c_, None, (12, "E_CONFIG_PRECEDENCE"), None
    # lie about the unsigned leaf index of the late config: step 1 cannot tell
    lied = copy.deepcopy(c_)
    cfg = b[1][-1].value
    k = H(enc(cbor2.CBORTag(18, [cfg[0], {}, cfg[2], cfg[3]])))
    lied["proofs"][k] = (0, lied["proofs"][k][1])
    yield "late config with a false leaf index", b, lied, None, \
        (12, "E_CONFIG_PRECEDENCE"), None

    # step 13
    b, c_ = build(with_assurance(exp=S0 + 10))
    yield "assurance expired before TS time", b, c_, None, (13, "E_ASSURANCE_BINDING"), None
    b, c_ = build(with_assurance(period_end=S0 - REVIEW - 1))
    yield "monitoring period too old at ts", b, c_, None, (13, "E_MONITORING_STALE"), None
    b, c_ = build(with_assurance(period_end=S0 + 10 - REVIEW))
    yield "monitoring current at ts, stale at TS time", b, c_, None, \
        (13, "E_MONITORING_STALE"), None

    # step 14
    b, c_ = build(status=2)
    yield "assurance suspended", b, c_, None, (14, "E_ASSURANCE_STATUS"), None

    # revocation: the Appendix A vector, registered after every receipt
    def revoked_log(ss):
        return default_log() + [("revocation", ss, S0 + 20)]

    def revoke(iss, sub, target):
        """target: the Signed Statement being revoked."""
        return statement(iss, sub, {1: 8, 2: statement_digest(target), 3: 1, 4: S0 + 20})

    appendix = V["revocation_ss"]
    # its iat is later than every receipt, and step 4 still fails them all
    assert V["REVOKED_AT"] > max(r[14] for r in RECS) // 1000
    b, c_ = build(revoked_log(appendix))
    yield "Appendix A revocation of the credential", b, c_, None, (4, "E_CREDENTIAL"), None
    # gap: the producer registers it, then leaves it out of the Bundle
    yield "same revocation left out of the Bundle", edit(b, lambda x: x[1].pop()), c_, \
        None, "PASS", None
    b, c_ = build(revoked_log(revoke(ASSESSOR, AGENT, statement(HARNESS, AGENT, cred))))
    yield "credential revocation from another Issuer ignored", b, c_, None, "PASS", None
    b, c_ = build(revoked_log(revoke(REGISTER, V["LOGICAL_ID"], statement(REGISTER, V["LOGICAL_ID"], reg))))
    yield "agent registration revoked", b, c_, None, (4, "E_REGISTRATION"), None
    b, c_ = build(revoked_log(revoke(SA, V["LOGICAL_ID"], statement(ASSESSOR, V["LOGICAL_ID"], assurance))))
    yield "assurance revoked by the Supervisory Authority", b, c_, None, \
        (14, "E_ASSURANCE_STATUS"), None

    # a removed receipt breaks the epoch check, which the draft makes before an
    # epoch's TS time is used, so it is reported ahead of step 6
    gap = edit(full, lambda b: b[2].pop(1))
    yield "receipt removed from the chain", gap, cp, None, (7, "E_EPOCH_ROOT"), None


def main():
    failed = 0
    for name, bundle, cp, policy, want, note in cases():
        got, notes = run(bundle, cp, policy)
        ok = got == want and (note is None or any(note in n for n in notes))
        failed += not ok
        print("ok  " if ok else "FAIL", name, "->", got, "" if ok else f"(wanted {want})")
    full, _ = build()
    (HERE / "complete-bundle.cbor").write_bytes(enc(full))
    print(f"{failed} failed; complete-bundle.cbor is {len(enc(full))} bytes")
    return failed


if __name__ == "__main__":
    raise SystemExit(bool(main()))
