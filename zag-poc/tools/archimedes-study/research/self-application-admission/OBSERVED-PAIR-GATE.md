# Compiler self-application: a conservative observed-pair gate

Research-only successor to the default Performance → Efficiency admission model in b4de8e6. No compiler was rebuilt or timed here. The new model is a small exact-integer check of synthetic **raw pair** receipts, not a statistical confidence procedure and not a native measurement tool.

## Actual source audit

At b4de8e607a5d88abdf4fc496df0d5349f6119a48:
- `zag-poc/tools/archimedes-study/main.syl:74–108`: compiler image checksum verification is available but optional. For recursive compiler adoption it must be mandatory, with the expected identities supplied independently.
- `score.syl:52–74,143–185,325–378`: v3 validates the predeclared schedule, source-status metadata, process and workload-source digest fields, captured outputs and consistent emitted-image identities. Those checks are useful; they do not identify the actual executed bytes independently of the collector. v2 is runner-attested and cannot qualify a recursive self-application receipt.
- Independent Astra source review: `zag-poc/bootstrap.sh:249–265,290–296,309–315` hashes its compiler source graph at stage boundaries, permits convergence at stage 3–6, then builds the planner and moves final outputs. The cleanup at 119–125 deletes stage artifacts. Recursive admission must preserve/verifiably bind the actual stage chain, require stage2=stage3 for this declared campaign (later convergence is a separate observation), bind the planner source/image and recheck the graph after planner build. A stable binary is not by itself a correctness proof.

## A bounded experiment

The modeled quantity is the maximum, across every declared observed candidate/reference pair for that metric, of the exact conservative ratio (candidate ticks + u)/(reference ticks − u), with u the predeclared absolute timer uncertainty. The denominator must be positive. The phase-one reference image remains the comparison image for the efficiency layer. Before and after each group, same-image A/A controls must pass a predeclared *stability* limit in both directions; the limit creates no performance slack. Every expected row is consumed exactly once and in the predeclared alternating order, and the model refuses missing, duplicate, reordered or extra trials. A single pair whose upper bound exceeds 1 refuses the candidate, even if all the other pairs look fast. An observed tie inside the timer error bound is inconclusive, not a victory.

The maximum-bound rule is deliberately stringent and is a finite observed-pair property, not an inference about future runs, true timer error, thermal/load effects, statistical non-regression, or unmeasured workloads. A subsequent physical collector must establish calibration, execution/source identity, predeclared sample design, independent correctness, confidence methodology and locked resource limits. This model does not claim to replace the existing study scorer or promote any compiler candidate.

Verification: 18/18 synthetic controls executed in an isolated JavaScript evaluator, including one positive and 17 refusals. Example measured-tick model upper bound = 981/999; **not an Archimedes speed measurement**. Source and receipt are present for review. No production activation, default changes, native benchmark or self-host run.

Independent receipt-binding model: Astra executed 26/26 synthetic controls (one coherent accepted fixture and 25 refusals) against a separately trusted symbolic observation map. It rejected stale or substituted stage executables, dependency closure drift, wrong target/flags, reused output identities, missing/duplicate trials, inconsistent oracle/collector identity, unstable controls and campaign replay. This is independent model evidence reported by the reviewer, not cryptographic attestation or an OS execution claim; the companion implementation is not included in this checkpoint.

## Existing native evidence path to reuse

`zag-poc/selfhost/native/znc.syl:41–42` imports both parser-retained `source_closure.syl` and `native/build_evidence.syl`. The native evidence implementation already binds compiler image/pin/source closure/target/configuration and exact argv (91–125), uses fresh-output handling and writes completion receipt last (137–171). It is a stronger inner receipt than an unverified digest string. Its preflight currently refuses `--archimedes=off|performance|balanced` and the math axis (57–64) and restricts explicit targets (79–83); therefore this existing path cannot yet produce a genuine receipt for the candidate policy comparison by omitting those arguments. A narrow adapter must bind resolved policy semantics and exact args, with independent actual process/source/artifact verification. No code change to the native gate was made here.
