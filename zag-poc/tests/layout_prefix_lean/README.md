# Focused candidate: reuse ordinary struct prefixes

This is a scratch-only research candidate for historical research compiler
`ea97dbe2ab4582625db872f1dddd4dad60ef5bed`, not current main or a rebuilt
standard CLI. The companion [observation](../layout_prefix_shadow/README.md)
measured legacy work, not actual cache hits.

Each compilation owns its own memo keyed by finalized declaration ordinal,
after existing raw-name matching. A field still resolves to the first matching
field in order. A valid cached prefix can extend from its last checked
boundary; a nested lookup uses stable array indices across growth.
Non-C/non-packed ordinary fields use the exact old size recurrence. Tail
alignment and empty size still use legacy logic. Special representations,
ambiguous child sizes, missing fields and partial prefixes are not cached.
Pointer recursion is terminal; a by-value cycle is refused. The gate
admits only the historical non-dynamic, non-object, non-edition, unchecked
route. Unknown enum sizes can prevent caching an otherwise repetitive type,
so the shadow's projected work reduction is not an observed candidate
statistic. No production source is changed by this package.

## Reproduce and verification

    bash tests/layout_prefix_lean/run.sh /path/to/historical/git/repo /tmp/layout-run /path/to/lean-driver 2

The baseline is the exact indexed focused compiler driver documented in
the [observation](../layout_prefix_shadow/README.md). The runner builds the
candidate with the pinned seed; its measurement path includes the small
focused-driver dispatch change for an untimed same-process A/B/A test.
This campaign measures the candidate driver as built, not a subtraction
of that wrapper change or a full self-hosting bootstrap.

All timed ELFs and downstream checks were exact, including parser-produced
packed bytes and pixel-emitted bytes. Untimed controls verified generic and
nested aggregates, explicit alignment, C/packed fallback, and compilation
of two types with the same name but different layouts within a single process
(A/B/A => 24/40/24). A missing field produced the same diagnostic and no
output; the candidate refused a direct by-value cycle without an ELF.

## Observed compiler cost

Pinned CPU 2, Xeon Platinum 8573C, four balanced randomized serial pairs
per compiler workload. The same executable output was independently checked
after every measured compilation. Times include setup. Wall and CPU changes
are median **paired** cost changes; RSS is median per-process peak.

| Workload | Wall medians base → candidate | Paired wall reduction | Paired total-CPU reduction | Peak RSS base → candidate |
| --- | ---: | ---: | ---: | ---: |
| Parser/encoder | 8.043 → 5.425 s | 32.79% (4/4) | 32.78% | 99,068 → 96,682 KiB |
| Pixel backend | 9.136 → 5.943 s | 34.87% (4/4) | 34.87% | 101,236 → 98,804 KiB |

Small scalar, ordinary-aggregate, C/packed fallback and aggregate-copy
tests ran 16 balanced paired batches of 16 compile processes per arm.
All favored the candidate in median wall and total CPU in this run; some
individual blocks did not, and total CPU does not guarantee identical
user/system CPU splits. These checks do not establish a production
non-regression floor or justify changing current defaults.

Candidate driver SHA-256:
`f917b11f325841888ff58cdbabd4494ce9f46930aad028beb52bfa1fb13db983`.
See [paired blocks](blocks.csv), [per-process data](process.csv.gz),
and [untimed native checks](checks.txt).
