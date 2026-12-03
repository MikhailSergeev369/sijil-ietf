# Complete Bundle reproduction report

Mikhail Sergeev  
3 December 2026

## Result

The unchanged author-supplied `vectors/test_bundle.py` at commit
[`f71ff596f3ed23a9025e6d282c41bd758dfe2784`](https://github.com/devinwarp/sijil-ietf/tree/f71ff596f3ed23a9025e6d282c41bd758dfe2784)
was run in a separate Python environment. All **36 test cases matched their expected outcomes**:
**12 PASS verdicts and 24 expected rejection verdicts**. The process exited with code **0**;
fixture stderr was empty. The final stdout line was:

```text
0 failed; complete-bundle.cbor is 7626 bytes
```

The regenerated Bundle is **byte-for-byte identical** to the separately preserved,
pinned `vectors/complete-bundle.cbor`. Both are **7,626 bytes** with SHA-256:

```text
9e13f7ed89d7d1273fcc1e7630fe53c50a20a0090f3820f49f005e7f7be9d432
```

This records a reproduction of the author's supplied implementation and cases.
The scope is the complete-Bundle baseline. The separate shared-gateway proposal
has not been implemented or exercised by this run.

## Source and input preservation

The source is `devinwarp/sijil-ietf` at the exact commit above. The retained
execution snapshot contains the README, LICENSE, and all nine files in `vectors/`:
**11 files, 71,073 bytes**. Other draft documents are not needed by these scripts
and are omitted from this snapshot.

Every retained file's byte count and recomputed Git blob SHA-1 matches the pinned
GitHub metadata. The full tree inventory was also recomputed, giving Git tree
`bfecca8c2e449d73f7fb242c76d5d83b8c34b6aa`. File SHA-256 values and pinned source links are in
`input/SOURCE-MANIFEST.json`; the tree inventory is in `input/GIT-TREE.json`.

The original snapshot was kept separately and made read-only. Execution used a
regular-file working copy. All 11 original files remained unchanged, and all
11 working-copy files, including the overwritten Bundle, have the same bytes as
the corresponding pinned inputs after the run.

The author script executes sibling `make_vectors.py` inside a temporary directory.
It constructs its own Bundle and writes `complete-bundle.cbor` after the cases,
even if a case comparison fails. It does **not** load the supplied `.cbor` as its
input. The byte comparison reported here was therefore performed separately
after execution against the preserved original. The run log alone does not
establish this byte-identity result.

## Environment and execution record

| Item | Recorded value |
| --- | --- |
| Python | 3.12.16 |
| Platform | `Linux-6.18.64-x86_64-with-glibc2.41` |
| uv | `uv 0.13.9 (x86_64-unknown-linux-gnu)` |
| cbor2 | `6.3.0` |
| PyNaCl | `1.6.2` |
| cffi | `2.1.1` |
| pycparser | `3.12` |
| Start, UTC | `2026-12-03T17:22:16.756910+00:00` |
| Finish, UTC | `2026-12-03T17:22:16.929673+00:00` |
| Recorded invocation count | 1 |
| Exit code | 0 |

Dependencies were resolved before execution, fixed by version and permitted
distribution hashes in `evidence/requirements.lock`, and installed into a fresh
virtual environment with `uv pip install --require-hashes`. The lock covers the
four packages listed above. The exact environment setup commands and their
output are retained in `evidence/environment-setup/`.

The README's dependency-launch command is:

```sh
uv run --with cbor2 --with pynacl python vectors/test_bundle.py
```

For this recorded run, dependency installation was performed separately, then
the same unchanged script was invoked from the working repository root as:

```sh
../.venv/bin/python -I -B vectors/test_bundle.py
```

`-I` selects Python isolated mode and `-B` prevents bytecode-cache writes.
The full observed paths and invocation are retained in `evidence/result.json`.
The process received only explicit PATH, locale and temporary-directory settings.
This is not a network sandbox claim. Static inspection found no direct network
or subprocess calls in the two repository scripts; dependency installation
preceded the fixture run. No deployed SCITT or backend service was exercised.

`evidence/FREEZE.json` was written before the recorded execution. Its SHA-256 is
`fbeb8ac828efeb587b25169dcc3d8911d40c90af96e1bc3991ed0d7db980c1f6`. It binds selected source hashes, the dependency lock,
environment record, command, working directory and expected case counts. The
timing record uses the local clock; it is not an externally witnessed timestamp
or an attestation that no other execution could exist.

## Observed case results

“Matches” means that the verifier's result matched the expected verdict in the
pinned author's test. For cases with a required note substring, the unmodified
script also checked that substring before printing `ok`. A successful negative
test returns its expected rejection; it is not an admitted input.

| # | Author's case | Observed verifier result | Test comparison |
| --- | --- | --- | --- |
| 1 | complete Bundle | PASS | Matches |
| 2 | statement with no Receipt | step 1: `E_RECEIPT_SIG` | Matches |
| 3 | Receipt signature altered | step 1: `E_RECEIPT_SIG` | Matches |
| 4 | partial epoch with inclusion paths | PASS | Matches |
| 5 | partial epoch, tree-size altered | step 7: `E_EPOCH_ROOT` | Matches |
| 6 | partial epoch, leaf-index altered | step 7: `E_EPOCH_ROOT` | Matches |
| 7 | epoch count wrong | step 7: `E_EPOCH_ROOT` | Matches |
| 8 | no TS time, strict policy | step 4: `E_REGISTRATION` | Matches |
| 9 | no TS time, policy accepts | PASS | Matches |
| 10 | ts later than TS time | step 4: `E_REGISTRATION` | Matches |
| 11 | ts later than TS time, policy accepts unestablished | step 4: `E_REGISTRATION` | Matches |
| 12 | ts later than TS time, within skew allowance | PASS | Matches |
| 13 | registered in the same second as ts | PASS | Matches |
| 14 | iat one second before the second of ts | step 4: `E_REGISTRATION` | Matches |
| 15 | fractional iat earlier than ts within the same second | PASS | Matches |
| 16 | fractional iat just inside a window end | PASS | Matches |
| 17 | runtime identity window ended before TS time | step 5: `E_RUNTIME_IDENTITY` | Matches |
| 18 | same, within delay allowance | PASS | Matches |
| 19 | epoch registered at credential exp | step 5: `E_RUNTIME_IDENTITY` | Matches |
| 20 | credential expired before TS time | step 9: `E_KEY_CURRENCY` | Matches |
| 21 | all epochs registered late, policy accepts | PASS | Matches |
| 22 | no signed checkpoint, strict | step 12: `E_CONFIG_PRECEDENCE` | Matches |
| 23 | no signed checkpoint, policy accepts | PASS | Matches |
| 24 | checkpoint signature bad | step 12: `E_CONFIG_PRECEDENCE` | Matches |
| 25 | config registered after the epochs | step 12: `E_CONFIG_PRECEDENCE` | Matches |
| 26 | late config with a false leaf index | step 12: `E_CONFIG_PRECEDENCE` | Matches |
| 27 | assurance expired before TS time | step 13: `E_ASSURANCE_BINDING` | Matches |
| 28 | monitoring period too old at ts | step 13: `E_MONITORING_STALE` | Matches |
| 29 | monitoring current at ts, stale at TS time | step 13: `E_MONITORING_STALE` | Matches |
| 30 | assurance suspended | step 14: `E_ASSURANCE_STATUS` | Matches |
| 31 | Appendix A revocation of the credential | step 4: `E_CREDENTIAL` | Matches |
| 32 | same revocation left out of the Bundle | PASS | Matches |
| 33 | credential revocation from another Issuer ignored | PASS | Matches |
| 34 | agent registration revoked | step 4: `E_REGISTRATION` | Matches |
| 35 | assurance revoked by the Supervisory Authority | step 14: `E_ASSURANCE_STATUS` | Matches |
| 36 | receipt removed from the chain | step 7: `E_EPOCH_ROOT` | Matches |

The raw output is `evidence/stdout.txt`, and the structured transcription is
`evidence/cases.json`. Expected values in that transcription were checked against
the pinned source; the output itself remains the primary run record.

## Interpretation and limits

1. **Reproduction scope.** The result supports reproduction of this pinned
   implementation with the recorded dependencies and cases. It does not establish
   an independently authored verifier or full protocol conformance.
2. **Verification coverage.** The README and source limit the verifier to the
   portions of steps 1–14 needed by these fixtures. Sub-agents, admission,
   delegation status and Linked Verification are not implemented. Payload
   well-formedness checking is limited to deterministic encoding rather than full
   CDDL validation.
3. **Synthetic service and checkpoint.** Keys, statements, Transparency Service
   behavior and status data are deterministic test material. The signed
   checkpoint is a format invented for this test and passed out of band; the
   serialized complete Bundle does not contain every verifier input.
4. **Policy-qualified PASS.** The no-TS-time and late-epoch acceptance cases
   require a note that currency is not established. The no-checkpoint acceptance
   case requires a note that configuration precedence is not established.
   The unchanged harness checks each required note substring before printing
   `ok`; successful stdout does not reproduce those note strings. These outcomes
   are explicitly allowed by the selected test policies.
5. **Omitted revocation.** The included credential-revocation case is rejected
   with `E_CREDENTIAL`. The case with that same revocation omitted from the Bundle
   deliberately returns PASS. The result demonstrates a limit of the supplied
   evidence; it does not show that no revocation exists outside the Bundle.
6. **Gateway and effects.** This run supplies no execution result for the proposed
   shared-gateway fixture and no evidence of backend admission or application
   effects in a live system.

## Reproduce and inspect

See `REPRODUCE.md` for the portable commands. Before running them, use
`python verify_artifacts.py` to check every file in `MANIFEST.sha256`, the retained
input hashes, native output counts and the preserved/generated Bundle pair.
That checker only inspects retained artifacts; it does not rerun the fixture.

The package retains both source and regenerated binaries, the dependency lock,
the pre-run freeze, exact stdout/stderr, the recorded result and all case results.
It contains deterministic test keys, but no account credentials or correspondence
history. No upstream publication,
PR change or email transmission is part of this reproduction record.

## Primary sources

- [Pinned README and run instructions](https://github.com/devinwarp/sijil-ietf/blob/f71ff596f3ed23a9025e6d282c41bd758dfe2784/README.md)
- [Pinned test verifier](https://github.com/devinwarp/sijil-ietf/blob/f71ff596f3ed23a9025e6d282c41bd758dfe2784/vectors/test_bundle.py)
- [Pinned generator](https://github.com/devinwarp/sijil-ietf/blob/f71ff596f3ed23a9025e6d282c41bd758dfe2784/vectors/make_vectors.py)
- [Pinned supplied Bundle](https://github.com/devinwarp/sijil-ietf/blob/f71ff596f3ed23a9025e6d282c41bd758dfe2784/vectors/complete-bundle.cbor)
