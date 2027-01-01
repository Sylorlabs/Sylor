# Long-block affine exact scorecard (67M changing queries; confidence stop)

Source-only experiment checkpoint. Same prior stage1 SHA256 540ce69448e816c847382459207fc27ce24efabbfd5ed4c767a902415aa2ef83 and sealed V2 stage1 SHA256 2e10cc4e78aa07903a233b4375eb13eb43e6f31306dbf9c5883b04d5fe333b18, source pin 768af7d24da6fb2282701101172373f09bc0f145. Source seal/ABI/native compiler gates preceded this workload. This is a distinct longer workload, not a changed score for the prior bulk dataset experiment.

## What passed

- Locked same 262,144-row signed time-unit corpus. Each invocation runs 256 passes (67,108,864 actual dynamic queries), same fixed runtime seed, unique 32-bit mask XOR on third input and rotating split traversal. No identical pure loop repetition, matched input transformation and exact ceiling in all languages. All weighted sums bounded to signed i64. Source gate requires no per-operation rational normalization.
- Actual 14 executables compiled once with matched ordinary sources and strongest optimized C17/C++20 original quotient and signed-remainder ceiling controls; old/V2 unmarked f32/f64 binaries byte-identical, actual V2 proof-owned native leaf selected.
- 3 full ordered transformed passes (0,127,255) × 262,144 × 14 executables = **11,010,048 actual byte-equal validated row outputs**. All 12 measured modes also passed complete 256-pass weighted signed/absolute checksum against independent vector int64 exact and IEEE oracle. The full-query oracle used directed Fraction samples, correct floor-to-ceiling integer rule, explicit binary32/64 grouping. Full oracle disagreements vs exact: f32 14,388,263 / 67,108,864 (max 24 whole units), f64 127 (max 1). These are oracle totals and validated complete checksums plus three actual row passes—not 67M separately verified actual row outputs.
- Independent actual emitted machine inspection for all 12 measured executable roles, receipt SHA256 0fbe2901d30c95859eff971ee63487ad1fb0d5cfd7a0e6e218bf195cebf98224. Each disassembly SHA and exact binary hash verified, outer 256 iterations, split ranges, mask change and arithmetic retained. Exact V2 leaf 17 static instructions/68 bytes, no stack traffic; optimized C/C++ use stronger ordinary compiler-generated exact arithmetic. Important noise control: independent review found optimized C17/C++20 exact-original timed loop bytes identical for this workload (428 bytes, SHA256 cba1b8700325b17e34ba3af3acfd181bf570cf57c24ac5ab4a58668a5b203131), and exact remainder timed loop bytes identical (407 bytes, SHA256 24e9ef2bb0c9243043368cccba51d2e443a775b9a1092b04c406b1e88246e9a2). Setup/PLT differences not included.

## A/A actual stop — no comparative numbers

One authorized long-block run, fixed 256-pass process per invocation, preload/quiet and strict five identical pairs on exact modes first. CPU2 was 100% idle with 0 steal in the measured preflight. Minimum completed invocation kernel duration was 205,387,984ns (threshold 100ms). All 42 completed A/A checksums passed.

| Exact mode | Identical A/A pairs | Median max/min | Max |
| --- | ---: | ---: | ---: |
| Prior Sylor | 5 | 1.038 | 1.117 |
| Sealed V2 Sylor | 5 | 1.095 | 1.120 |
| C17 original | 5 | 1.080 | 1.281 |
| C17 remainder | 5 | 1.040 | 1.138 |
| C++20 original | 1 | 1.451 | 1.451 |

Thresholds preregistered: median ≤1.10 and every pair ≤1.30; the C++20 first pair violated 1.30, so runner exited3 immediately. No remaining C++ remainder/approximate A/A or any comparative rounds were run. **No comparative timing, no speed parity conclusion, no retry.** Long blocks improved confidence for four modes, but environment instability still invalidated the full comparison. Identical native C/C++ timed loop bytes strengthen this caution. Native clock-loop diagnostic also preserved, not subtracted from measurements. A stable authorized physical x86 host would be preferable for a future distinct approved attempt, without changing completed evidence.

## Reproduction and receipts

Historical hardened protocol source under protocol/ includes locked prior sources/std references, source generators, independent vector/Fraction oracle, preparation and actual runner. To reproduce, use a fresh copy of protocol/ and create a tar archive rooted at that directory name for prepare.sh's byte identity check; record the new actual archive identity, not the historical archive hash. Run only after V2 native/ABI/source-seal gates, authorized isolated x86 build, actual independent per-role machine inspection receipt and CPU approval. Preparation requires matching compiler/dataset hashes and fixed ordinary x86 flags; full row/weighted checksum validation precedes A/A. Runner external watchdog ≤605s; internal 600s overall/30s subprocess, exact-first five A/A pairs and seven adjacent randomized comparisons only if all pass. No performance claims from phase=validate. Source code and data generators; no binaries or input data in this checkpoint. Historical actual generated source files in generated/. Receipt paths under receipts/validation-only and receipts/aa-stop retain independent machine inspection and all 12 textual actual disassembly records; disassembly byte hashes match original inspection. Numeric JSON and raw logs unchanged except disclosed private path/header redactions where applicable; receipt-manifest.json records original and published hashes. Actual timing raw includes the prior validation-only 54 invocation records before the later authorized runner; only the subsequent records were part of the confidence stop, no comparative records.
