"""Small standalone synthetic control, not the retained V11 corpus.
Run: python -m pip install cryptography; python decision-link-control.py
Public deterministic test keys; never use in production.
"""
import hashlib, json
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

def enc(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":")).encode()

def key(role):
    return Ed25519PrivateKey.from_private_bytes(hashlib.sha256(("test-only:"+role).encode()).digest())

def sign(role, body):
    return dict(role=role, body=body, signature=key(role).sign(enc(body)).hex())

def valid(record, role):
    try:
        if record["role"] != role:
            return False
        key(role).public_key().verify(bytes.fromhex(record["signature"]), enc(record["body"]))
        return True
    except (ValueError, KeyError, TypeError):
        return False
    except Exception:
        return False

def assess(e, b):
    z, q = e["body"], b["body"]
    bok = valid(b, "backend") and (q["attempt"], q["peer"]) == ("a", "B") and q["decision"] in ("allow", "block")
    eok = valid(e, "observer") and (z["attempt"], z["worker"], z["peer"], z["stage"], z["point"], z["complete"]) == ("a", "G/7", "B", "egress", "interface", True)
    decision = ("supported" if q["decision"] == "allow" else "refuted") if bok else "unknown"
    link = ("supported" if z["stream"] == q["stream"] else "refuted") if bok and eok else "unknown"
    return decision, link

# Retained V7 endpoint-derived binding values. Interface and decision records below are synthetic.
A = "b2ff2b1cb311a62236481a403f627c8a1fbfe9ed776d771c3111770904fb0162"
B = "a3fec349a9d635f477e04cd3b7d35aa720da80c5011d0943754cd7a39e09faca"
cases = [
    ("same_allow", "allow", A, "interface", False, ("supported", "supported")),
    ("same_block", "block", A, "interface", False, ("refuted", "supported")),
    ("cross_allow", "allow", B, "interface", False, ("supported", "refuted")),
    ("cross_block", "block", B, "interface", False, ("refuted", "refuted")),
    ("endpoint_only", "allow", A, "endpoint", False, ("supported", "unknown")),
    ("invalid_observer", "allow", A, "interface", True, ("supported", "unknown")),
]
if __name__ == "__main__":
    for name, decision, stream, point, corrupt, expected in cases:
        e = sign("observer", dict(attempt="a", worker="G/7", peer="B", stage="egress", point=point, complete=True, stream=A))
        b = sign("backend", dict(attempt="a", peer="B", decision=decision, stream=stream))
        if corrupt:
            e["signature"] = "00"
        actual = assess(e, b)
        print(name, actual)
        assert actual == expected
    print("6/6")
