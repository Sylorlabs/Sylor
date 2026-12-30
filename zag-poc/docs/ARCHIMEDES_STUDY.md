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

## Public C and C++ comparison

The separate `archimedes-contest` entry point scores a preregistered public
comparison. Existing paired-study archives lack the rival roster, controls,
and independent review required for this verdict.

```sh
cd tools/archimedes-study
/path/to/archimedes contest.syl --target macos-arm64 \
    --no-zagd --no-foreground-cache --no-analyze -o /tmp/archimedes-contest
/tmp/archimedes-contest
/tmp/archimedes-contest plan.tsv "$PINNED_PLAN_SHA256" trials.tsv review.tsv "$PINNED_REVIEW_SHA256"
```

The tool runs offline, reading the three explicitly supplied records. Take
the plan digest from the independently held preregistration published before
collection. Take the review digest from the independent reviewer after
collection. The caller establishes the origin of both pins. The scorer
checks binding, coverage, clocks, results and statistics. The reviewer
examines the original source and artifacts, timer captures, independence of
pairs and sessions, machine comparability, advertised optimization options,
eligibility of every contender, and work and tuning audits. Retain the
original capture archive and its SHA-256 with that independent record. The
scorer reads the review's archive identity and trial receipts. The reviewer
verifies the original files against them.

Exit status 0 means the complete reviewed evidence qualifies on the recorded
host. Status 1 reports incomplete coverage, no qualification, or an explicit
synthetic fixture. Status 2 reports invalid evidence, a mismatch or
incorrect use. Running without inputs lists the missing evidence.

### Required coverage and outcomes

All four workloads must have C, C++ and Sylor entries in each cell
`equivalent_equal`, `equivalent_unrestricted`, `fastest_equal`, and
`fastest_unrestricted`. Equivalent cells use the same declared work
contract. Fastest cells admit alternative algorithms that produce the
same correct result. Equal cells cap the total declared tuning effort
per language per workload and cell using the same run and time budgets.
Unrestricted cells still record actual declared effort and use the same
fixed sampling and execution deadlines. Measure fresh source-to-runnable
artifact preparation, including required linking, and fresh application
execution with the pinned arguments and inputs, including startup and
observable output. Apply the same preparation, cache, and timing boundary
to all contenders and document it in the reviewed environment record.

For each candidate, independently compare preparation and execution against
each eligible C or C++ build. Different rivals can lead the two metrics.
A cell counts as a win only if one Sylor entry wins both metrics against
all rivals. All four cells must win on one shared workload. For every
other required cell, at least one Sylor entry must have wins or credible
ties on both metrics against every rival. The report names the first
predeclared eligible entry when there is more than one.

Each paired duration has a two-sided uncertainty guard of one predeclared
timer tick. With a conservative interval for the Sylor-to-rival ratio, the
five one-sided sign tests count ratios at most 0.99, below 1, above 1, above
0.99, and below 1. The tail calculation rounds upward. The threshold is
floor(50,000 / number of tests) parts per million for a familywise bound of
0.05. The family includes every predeclared comparison and both controls
for every cell, two metrics and five tests each. Win and equivalence claims
also require a strict majority among each run order in every session.
Independence within each test is a collection requirement. The report's
five `session_order_majorities` characters say whether each direction in
the preceding probability columns cleared both order majorities in every
session.

A win requires reliable improvement of at least 1%. A statistically reliable
slowdown blocks qualification even inside the equivalence band. A tie
requires both strict equivalence bounds inside ±1% and no statistically
reliable slowdown. A reliable gain smaller than 1% can count as a tie if
equivalence is established. Unresolved metrics block that contender.
Apparent directional differences for an identical process identity are
reported as drift. Each same-identity control must establish equivalence
without reliable drift before any workload qualifies.

### File format v1

Use UTF-8 text with LF endings and exact tab-separated columns. Each line
ends in LF. The headers below are literal. Keys and rows occur in the listed
order. SHA-256 fields are lowercase 64-digit hexadecimal. UTC timestamps
are `YYYY-MM-DDTHH:MM:SSZ`. Identifiers use up to 64 lowercase letters,
digits, underscores or hyphens. Integer fields are unsigned decimal with
no leading zeros. Times and budgets other than UTC dates use nanoseconds.

`plan.tsv` starts with `archimedes-contest-plan-v1`, followed by key and
value rows in this order.

| Key | Value |
| --- | --- |
| `mode` | `public` for a real preregistration |
| `registered_utc` | Time this plan was pinned |
| `organizer`, `collector` | Identifiers recorded by the reviewer |
| `host`, `environment` | Digests of the frozen host and execution environment records |
| `timer_guard_ns` | Largest timing error per observation, from 1 ns to 1 s |
| `sessions` | 2–8 nonoverlapping sessions |
| `preparation_pairs_per_session`, `execution_pairs_per_session` | 8–128, even, at most 256 pairs across sessions for either metric |
| `preparation_budget_ns`, `execution_budget_ns` | Per-command wall deadlines, at most 24 hours |
| `equal_tuning_runs`, `equal_tuning_budget_ns` | Shared upper bounds per language in each equal-tuning cell |
| `entries` | Complete contender roster, up to 128 entries |

Next come four workload rows in order `loop_chain`, `buffer_reduction`,
`event_dispatch`, `record_scan`. Follow them with exactly the declared
number of entry rows. Column names in these format diagrams are placeholders
except for the initial record type.

```text
workload  name  input_sha  specification_sha  equivalent_work_sha  stdout_sha
entry  id  workload  cell  language  compiler_sha  source_sha  build_argv_sha  run_argv_sha  image_sha  algorithm_sha  work_sha  audit_sha  tuning_runs  tuning_ns
```

The execution witness and record scan input match the fixed benchmark
contracts above. The other three input digests identify empty input.
The independent reviewer checks that the specification and work records
describe the complete workload and arguments. For preparation, pin the
compiler, source bundle and full argument vector. For execution, pin the
resulting image and full argument vector. Use length-delimited argument
records so whitespace and empty arguments remain distinguishable. An
entry's audit record binds the correctness, eligibility and tuning evidence.

`trials.tsv` starts with `archimedes-contest-trials-v1`. For each session,
write its header followed by every scheduled trial.

```text
session  index  start_utc  end_utc
trial  session  pairing  metric  pair  position  entry  start_ns  end_ns  exit  host_sha  environment_sha  input_sha  compiler_sha  source_sha  argv_sha  image_sha  stdout_sha  stderr_sha
```

Session, pairing, pair and position indices are zero-based. Each session
starts with a control for each cell, then runs each Sylor entry against
every C and C++ entry in its cell, then repeats the controls. Iterate the
four workloads and four cells in the order above on each pass. Within a
cell, iterate each Sylor entry in roster order and then each rival in
roster order. Each control compares the first Sylor entry in that cell with
itself. For every pairing, run `preparation` first and `execution` second.
The Sylor side is first when the sum of the session, pairing, pair and
metric indices is even. All rows must have a valid nonoverlapping monotonic
clock interval, zero exit code and the pinned identities. Execution
receipts require the expected output and empty stderr. Overall limits are
60,000 receipts and 48 MiB.

`review.tsv` starts with `archimedes-contest-review-v1`. It has these key
and value rows in order, followed by one `verified` row for every entry
in roster order.

```text
plan_sha256  pinned_plan_digest
trials_sha256  verified_trial_log_digest
reviewer  identifier_distinct_from_organizer_and_collector
reviewed_utc  timestamp_after_all_sessions
capture_archive_sha256  retained_original_evidence_digest
scope  complete-correct-comparable
verified  entry_id  matching_audit_digest
```

Run the synthetic regression gate using a first-party native compiler.

```sh
ZNC=/path/to/archimedes bash tests/run_archimedes_contest.sh
```

The gate uses an explicit `--fixture` mode. Fixtures always receive a
nonqualifying verdict. No fixture duration represents a measured result.
