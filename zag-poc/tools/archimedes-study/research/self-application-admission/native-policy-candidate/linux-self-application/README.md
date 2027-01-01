# Actual Linux fixed-layout policy self-application

Research-only checkpoint of one completed bounded **native compiler self-application** campaign; no performance measurement, release, production source change or explicit Linux mode-axis selection. The exact prior source candidate was applied and built in the parent experiment recorded at `e7b54c844680f21a3926dd33115f5786064e21b7`. This campaign used that independently verified candidate image G0 (SHA-256 `f45ad2877cc48a80266f79a7cfeaa4814e33388f3a1a7efbc1ff9869822d0eea`) as the identical starting compiler for both arms.

## Exact protocol and source identity

- Managed Linux x86-64, one bounded execution, CPU2, predeclared interleaved order **off1, on1, off2, on2, off3, on3**. Each stage's real compiler process uses the previous image from its own arm, with exact compiler pin, analyzer enabled, explicit `--target x86-64` (canonical `linux-x86_64`), and `--no-zagd --no-foreground-cache --no-zagd-profile`. Each arm differs only in explicit `--archimedes-math=off|on`, **default mode selection remains 0, getter level 2, mode-axis label no-explicit-mode**. This is not a Performance/Efficiency evaluation.
- The candidate graph consists of 1,677 regular Git source/test/manifest/bootstrap files, verified against the clean known source tree except exact patched producer. Candidate 321-file source fingerprint `2c594a0e26a6b7ad77a73577792f3661fba7abfadd8f1e5cd9513899083f76ed`. Full source manifest exact archived SHA-256 `e7ac4bbb5bf689ba25e4fa280a58a489bbb327dca082bb88f18559281e1becd1`. The root manifest is edition2026 and has no compiler pin. Every stage used a fresh isolated physical source copy with read-only input trees at the **same canonical pathname**, separate private HOME, artifact, receipt/sidecars and CAS. No stage's advisory metadata was reused. Pre/post source contents and config absence were checked.
- Independent actual G0 closure collection: 115,225 exact bytes SHA-256 `fe8de84b74245f7be495eaf46b50a752577910014fde21bccaccc764e8d50892`. It contains 137 source rows, 10 resource rows, one manifest row, 333 explicit import edges and one empty manifest-pin row. Every input row was independently checked against pinned file bytes and exact resolved source ownership. Every receipted stage retained the very same closure bytes.
- `run_selfapplication.py` is the exact actual script (SHA-256 `751d471a8d43b54563ac7422e4f9e22a25b9ae649c4fc05e5510428fa81a91c2`); it imports the parent folder's existing `verify_policy_wire.py` (SHA-256 `0665e5c342da30520da1c0bcc8b89f61f2fe9f804aea02f0dfa72a0abb0186df`). The original predeclared plan SHA-256 is `6aabbd0c5e203bae2f0a425b4f195b9876d71234410acb394c26b08a97385c06`. See the clearly path-redacted plan copy and stage evidence. The raw hashes identify the original archived bytes, not the redacted text.

## Actual result

| Arm | G1 | G2 | G3 | G2=G3 complete bytes | Final runtime oracle |
|---|---|---|---|---|---|
| math off | verified | verified | verified | yes | exit 42 |
| math on | verified | verified | verified | yes | exit 42 |

All six actual fixed-layout ET_EXEC compiler images were completely byte-identical to G0 (12,338,896 image bytes) and every stage independently verified the exact 33 inner policy/source/argv fields, outer receipt, synthetic provenance, predecessor pin, actual artifact and CAS byte equality. The six input/receipt/provenance hashes differ because exact requested policy and output invocation identity differ. **There is no observed compiler-image difference between the math settings.** Thus no math transformation or performance improvement can be inferred.

Each final image compiled the same separate ordinary edition2027 runtime oracle (`helper(12)` computes 42); both actual executions returned 42 and oracle images were byte-identical, SHA-256 `b7410c578e09d6bdfcb391c282915ed01a1396011811740d517940576aede5ff`. The ordinary oracle route does not establish ordinary PIE equivalence to the fixed receipt writer.

All stage builds did publish advisory `.zag-cache/zagd/semantic.record` and `.zagd.semantic-ready` files in separate disposable source snapshots; these writes are explicitly reported. No claim that suppression disables every metadata write, establishes no stale reads in general, or authenticates process execution. Planner generation and candidate Mac policy routes are not part of this campaign.

## Recovered evidence

The raw completed archive SHA-256 `0334a9f663bea21bfdb5a863a35184e97fac3f8898ea5dbbf7b34e06b78eb4ee` (16,931,190 bytes) contains all six actual compiler images, raw receipts, outer/input/provenance fields and logs, exact plan, source manifest, independent closure, stage metadata, and both final oracle images, fixtures and results. The six CAS copies were checked against the actual image bytes but duplicate payloads were not archived. After a cloud executor was replaced, the exact archive was recovered and rechecked, all 91 manifest entries matched their hashes and all six recovered compiler files were compared byte-for-byte again. No compiler rerun was used to reconstruct evidence.

`postflight.json` is the exact original independent post-run byte/wire/graph check; `selfapplication-receipt.json` is the path-redacted compact review display of actual stage results and raw file hashes. Neither is an execution authorization token. No binaries, private absolute paths, raw logs or internal storage locator are published in Git.

For a deliberate future reproduction (not needed to validate this checkpoint), run the exact script from a disposable source snapshot with an exact independently verified G0. Its three arguments are an empty research-root directory, the pinned already-patched source directory, and verified G0 path. Set `PYTHONPATH` to the parent `native-policy-candidate/` to resolve the independent verifier. The outer cap was 900 seconds, each stage cap 240 seconds; no runtime measurement was recorded.
