# Archimedes paired measurement verdicts

The [study tool](../tools/archimedes-study) scores the eight planned wall-time
cells from `tests/run_archimedes_measure.sh`. Each cell identifies one of the
four Sylor workloads and either native compilation or execution. It accepts
current v3 campaigns and historical v2 campaigns.

## Run

On macOS arm64, build from the tool directory using a current native compiler:

```sh
cd tools/archimedes-study
/path/to/archimedes main.syl --target macos-arm64 \
    --no-zagd --no-foreground-cache --no-analyze -o /tmp/archimedes-study
/tmp/archimedes-study /path/to/core29/paired
```

The optional `--compiler-images BASELINE CANDIDATE` also rehashes the two
explicitly supplied local compiler images against the campaign's recorded
SHA-256 values. The files are read as data. The tool reuses the first-party
native SHA-256 implementation from the compiler and builds as an edition-2026
utility. The measured application bundle remains the runner's edition-2027
project.

## Collect a paired campaign

Run from the Sylor Git checkout on Apple Silicon macOS. Use a new output
directory whose parent exists and allows both compilers' scratch builds. For
example, compare optimization modes with a single compiler image.

```sh
BASE_ZNC=/path/to/archimedes ZNC=/path/to/archimedes \
BASE_ARCHIMEDES_MODE=balanced ARCHIMEDES_MODE=performance \
BUILD_RUNS=16 RUNTIME_RUNS=16 \
    bash tests/run_archimedes_measure.sh /path/to/results/modes
/tmp/archimedes-study /path/to/results/modes \
    --compiler-images /path/to/archimedes /path/to/archimedes
```

Keep the optimization mode equal on both sides to isolate the math policy.

```sh
BASE_ZNC=/path/to/archimedes ZNC=/path/to/archimedes \
BASE_ARCHIMEDES_MODE=balanced ARCHIMEDES_MODE=balanced \
BASE_ARCHIMEDES_MATH=off ARCHIMEDES_MATH=on \
BUILD_RUNS=16 RUNTIME_RUNS=16 \
    bash tests/run_archimedes_measure.sh /path/to/results/math
```

| Candidate setting | Baseline setting | Selections |
| --- | --- | --- |
| `ARCHIMEDES_MODE` | `BASE_ARCHIMEDES_MODE` | `default`, `off`, `balanced`, `performance` |
| `ARCHIMEDES_MATH` | `BASE_ARCHIMEDES_MATH` | `default`, `off`, `on` |
| `ARCHIMEDES_DATA` | `BASE_ARCHIMEDES_DATA` | `default`, `auto`, `full` |
| `ARCHIMEDES_RECURRENCE` | `BASE_ARCHIMEDES_RECURRENCE` | `default`, `auto`, `plain` |
| `ARCHIMEDES_REACHABILITY` | `BASE_ARCHIMEDES_REACHABILITY` | `default`, `auto`, `keep` |

Every selection starts at `default`, which omits that option from the
compiler command. An all-default side works without querying compiler help.
Explicit options require the selected image to advertise the corresponding
option and value. The runner records the five selections in table order for
each side. It rejects arbitrary flags and the combination of mode `off`
and math `on`.

Plan 16 to 256 pairs per phase for a verdict and set `BUILD_RUNS` and
`RUNTIME_RUNS` explicitly. The runner's shorter defaults are available for
exploration. `MIN_BPS` records the verdict threshold before collection and
defaults to 100. The v3 scorer uses that threshold and checks any explicitly
supplied `--min-bps` against it. For historical v2 campaigns the command-line
threshold supplies the study's planned value.

## Campaign evidence

A v3 run writes `plan.tsv` and its SHA-256 before the first timed command.
The plan fixes row order, phase, workload, pair, position, side and mode
including both runtime warmups for each workload. The plan also records the
SHA-256 of the pre-run campaign metadata. Metadata records both
compiler images and policies, the Git revision and dirty status, the
runner digest, and the common manifest, workload sources, witness and
input digests. `checkout-status.bin` holds the exact NUL-delimited Git
porcelain status. The runner checks the revision, status, and workload
source bytes again before publishing the campaign.

The runner verifies the compiler or application image before each timed
command, uses the same source bytes for each arm, checks repeated build
images for byte equality within an arm, and compares all runtime stdout
with independent expected results. `measurements.tsv` includes the image
digest, process digest, source digest, exit status, and captured stdout
and stderr digests for every successful trial. Actual captured output
and raw timing files are in `captures/`. The scorer rechecks the plan,
completion and provenance fields, every sample receipt and retained output,
and the exact runtime output. Warmups are audited and excluded from timing
distributions and verdicts.

The report's `image_relation` names byte-identical versus different outputs
for each workload. `identical-runtime-image` shows why observed noise
cannot be attributed to an optimization. A changed image digest and a
validated witness establish changed bytes and the same observable result
for the tested workload. These fields alone cannot identify which
transformation changed the image. Application binaries are represented by
their runner-verified SHA-256 digests. The archives are local measurement
records and may include compiler diagnostics and paths from the checkout.

Format v2 stores the expected witnesses and the reported image digests, with
per-sample validation attested by the historical runner. The current runner
uses one release path in the buffer reduction workload to satisfy the strict
edition-2027 ownership check. The scorer recognizes the historical v2 source
digest for that workload and verifies the current source for v3.

## Verdict rule

Choose the threshold and fixed sample counts before measuring. The default
threshold is 100 basis points, meaning the candidate must use at most 99%
of the baseline's elapsed time in a paired comparison. The table reports
both unguarded counts and counts that include one millisecond of timing
uncertainty on each observation. For each faster win, the candidate's
recorded time plus one tick must be at most 99% of the baseline's recorded
time minus one tick. The slower test applies the same rule with the
compilers exchanged. Ties, ambiguous near-threshold pairs, and all other
nonwins count against the proposed direction.

Test the threshold-win count in each direction against the upper tail of a
fair binomial count. This sign-count method makes no distributional
assumption about timings or effect sizes. Its probability bound assumes
independent paired outcomes with null win probabilities at most one half.
Balancing order reduces systematic first-position effects. Additional
protection requires a majority of guarded wins in each order. Dependence
between different tested cells is allowed under the Bonferroni correction.

The full family is eight cells times two one-sided directions. Each label
requires an upper-tail probability at most 0.003125, so the familywise
error bound is 0.05 under the sampling assumptions. The integer tail
calculation rounds up, and the output gives it in parts per million. At
16 pairs, 14 guarded wins clears the tail threshold and 13 does not.
The table's median times describe each side separately. They do not
decide the verdict.

- `faster` and `slower` indicate evidence at the chosen threshold and
  familywise error control.
- `unresolved` indicates insufficient directional evidence. Equal executable
  digests also leave runtime attribution unresolved. Equal compiler digests
  and equal declared policies leave v3 build attribution unresolved.
- `--min-bps N` accepts a predeclared threshold below 100 for a diagnostic
  family and labels the output `diagnostic-only`. Use a single planned
  threshold per campaign. Choosing among thresholds or stopping once the
  result is favorable invalidates the inference.

First-position counts and guarded wins are split by order. In the TSV,
`a` means the baseline ran first and `b` means the candidate ran first.

## Example evidence and tests

The core29 **paired** campaign used 16 compilation pairs and 32 execution
pairs per workload on an Apple M5. With the default threshold, all eight
cells have guarded wins in every recorded pair, split evenly between the
two orders. The core29 **noise** control planned only 12 compilation pairs
and is ineligible for a full-family verdict. These results describe the
specific pinned compilers, settings, hardware and workload campaign.

Run the native test gate from the checkout:

```sh
ZNC=/path/to/archimedes bash tests/run_archimedes_study.sh
```

The synthetic gate covers the 14-versus-13 sign-count boundary, a supported
slowdown, an identical-image case, millisecond ambiguity, a lower diagnostic
threshold, and order-specific bias. Invalid fixtures exercise trial plan,
capture, exit, process identity and provenance errors.
