# Focused same-image 2×2 checkpoint

This is the implemented counterpart of ../README.md. It builds and runs
one standalone frontend, **not** the normal compiler. No defaults or
production modes are changed. The ordinary source overlay is edition 2026;
flags are owned by the caller and carried explicitly through parser/import
constructors, nested copies and formatter. No global scope or compiler
bootstrap. A setup assertion and one subsecond seed arity rejection
exposed differently spaced resolver edges; the one actual lowering
finished in 16.241044536 seconds, exit 0. That build elapsed time is
provenance, not a compiler-speed comparison.

Use a clean b287e04 checkout at `PIN` (its zag-poc path), the existing
`tests/node_code_tag/oracle` package at `ORACLE` and external fresh
`WORK`, `RESULTS`:

```sh
python3 -B prepare_build.py "$PIN" "$ORACLE" "$WORK" --cpu 2
python3 -B inspect_trial.py "$WORK/token-probe" >"$WORK/machine-proof.json"
python3 -B check_trial.py "$PIN" "$ORACLE" "$WORK" ../baseline-machine.json --cpu 2
python3 -B measure_trial.py "$WORK" "$RESULTS" --cpu 7
```

Use available pinned CPUs. The inspector pins the verified native image
SHA; a changed layout requires inspecting its real dispatch again,
not editing the digest to bypass the guard. The verifier stages its
own normal safe sample files. Existing independent parser oracle
fixtures and actual compiler source corpora remain unmodified. Full
traces use path-derived IDs; don't compare absolute trace hashes from
different workspaces as if they were portable goldens.

`00/10/01/11` independently select projected kind and guarded enum
equality; `20/21` both select `00` for A/A, `st` verifies legacy
fallback without either experimental factor. No generic enum or parser
ABI promise. The output's P1 helper is call-free and uses current
index times the actual 56-byte element stride and offset 0. P0 gets
full Token, with two seven-word copies; E1 compares exact named
values after retained range gates, E0 calls stable `tk_code` twice.
The shared scaffold adds mode/index gates independently of those
effects, and includes a dormant validation trace branch at origin
marks. No trace output/diagnostic counters are enabled in measured
role; this is not a machine-perfect stock baseline.

### Existing grouping behavior, not an experimental regression

Initial parity run misclassified one expected status: `(1 + 2]`
was accepted by **legacy and every flag**, not introduced by this
work. The pinned `parse_primary` at lines 815–819 advances past the
closing token rather than checking its kind. It remains an explicit
known legacy permissiveness holdout, not a new parse rule. EOF,
missing input import and empty interpolation still reject identically
with their existing diagnostics. The first raw expectation failure
is recorded in `initial-oracle-expectation.json`, rather than
reported as a mechanically successful first run.

## Completed parity and performance results

Every factorial flag and both A/A aliases reproduced 70,948 exact
independently validated ordered origins per flag, 425,688 total, over
11 inputs. This combines the original 70,932-origin seven cases with
zero-length, final punctuation, trailing comment and Unicode/nested
interpolation cases. All six choices give the same 2,209 actual named
enum-pair comparisons each and the EOF sentinel check; the old fallback
also passes all 2,209. Four AST formatter-output holds pass, as do
exact error output and exit status for incomplete input E0001, empty
interpolation E0020 and missing import. Null or forged storage was not
executed. See `check-summary.json`.

The one CPU7 campaign used 2,088 checked fresh-process samples; 12
balanced blocks per workload, six opaque flag slots per block,
actual independent parser/encoder/x86/optimizer inputs (one process
per cell) plus five separate protected cases (five per cell).
All timed processes used the **same executable**, same argv lengths,
no event tracing and exact matching output. Times include file reads
and startup, not compiler build time. The measured `00` scaffold
is not an untouched compiler comparison.

Below: median paired **wall difference in milliseconds** with
approximate 90% bootstrap interval, conditioned on the other factor.
P = replace full Token acquisition with current-kind field projection.
E = replace two stable mappings with guarded enum equality.

| Real input | P when E off | P when E on | E when P off | E when P on | Interaction |
| --- | ---: | ---: | ---: | ---: | ---: |
| Parser | -0.43 [-12.07, 9.75] | -4.02 [-9.27, 5.85] | -17.61 [-27.27, -12.19] | -20.21 [-27.17, -10.98] | +2.73 [-18.83, 14.83] |
| ARM encoder | +0.07 [-4.38, 2.55] | -1.30 [-7.58, 6.40] | -2.72 [-6.47, -0.52] | -6.50 [-10.04, 0.39] | -4.60 [-6.85, 12.12] |
| x86 encoder | -0.91 [-3.87, 11.53] | -2.18 [-3.69, 0.69] | -7.79 [-11.19, -6.48] | -9.91 [-19.87, -7.10] | -0.66 [-9.12, 2.28] |
| ARM optimizer | -0.61 [-2.69, 7.01] | -1.94 [-4.07, 2.51] | -5.17 [-7.14, -2.87] | -5.34 [-13.08, -2.74] | -4.59 [-8.46, 1.42] |

Equality has the clearest signal on parser, x86 and optimizer
for both wall and user CPU; encoder user intervals still cross
zero. Projection's actual removed copies don't yield conclusive
wall improvement on any major input. There is no conclusive wall
interaction; user-CPU interaction is negative on x86/optimizer
but cannot be generalized. Do not add marginal medians to infer
the interaction.

Protected paths are reported separately in `results.json`.
Empty and x86 showed detectable old/old **A/A** asymmetry
(-0.192 ms and +4.800 ms medians respectively), so tiny
effects should not be overread. With equality on, projection
increased interpolation user CPU +0.102 ms [0.006, 0.164], a
protected concern; interpolation wall intervals remain
inconclusive. Qualified imports, variant/embed and formatter
do not establish a performance floor. **Defaults unchanged.**
A focused equality-only follow-up would deserve priority over
generalizing aggregate return projection, contingent on a
normal source acceptance/ABI proof and protected rerun.

`raw.csv.gz` contains every timed row; the raw gzip-expanded CSV
SHA is `ea8b2b18742f299cb0c373e8a85f01fb6d35513506124d71c7354bb9df1bd843`.
`results.json` preserves every conditional effect, order stratum, A/A
and interaction, with external input path prefixes redacted and
the original results SHA in metadata.
