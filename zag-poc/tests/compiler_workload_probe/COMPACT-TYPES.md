# Separate type identity from layout

A struct lookup only needs to see structs, and a named union lookup only
needs to see unions. The control walks the expanded declaration stream.
The candidate builds two ordered compact lists of borrowed names and
original declaration ordinals once, then searches only the appropriate
list. It keeps exact spelling, first match, and ordinal zero; it
doesn't predict the match, hash the query, change field/variant-owner
lookups, memoize sizes, or touch enum or alternate target lowering.

Apply `compact-type-list.patch` at repository root on `ea97dbe`. Build
`selfhost/native/peephole_source_probe.zag` in patched and unpatched
checkouts with the same checked-in seed and
`--no-analyze --no-foreground-cache --no-zagd`. Run
`compact_type_trial.py BASE DRIVER --cpu 1 --pairs 4 --csv FILE`.
Timing uses the focused driver's same owned pipeline and charges parsing,
list build/free, instruction lowering, and ELF creation. Downstream
execution is excluded. Four measured randomized pairs follow one warmup.
All runs used Xeon Platinum 8573C CPU 1.

| Compiler input | Baseline wall median | List wall median | Median paired wall reduction | List wins | Peak RSS baseline → list |
| --- | ---: | ---: | ---: | ---: | ---: |
| Parser/encoder | 14.675 s | 8.548 s | 41.58% | 4/4 | 96.36 → 96.73 MiB |
| Pixel backend | 16.704 s | 8.928 s | 46.37% | 4/4 | 98.46 → 98.83 MiB |
| Declaration-heavy type holdout | 0.260 s | 0.213 s | 16.28% | 4/4 | 16.21 → 16.21 MiB |

All timed ELF bytes matched, as did the emitted parser/encoder's
downstream packed compile output. Seven runtime oracles covered qualified
nested generics, interface dispatch, structs inside tagged unions inside
structs, optional payloads, and a generated declaration-heavy holdout
with both variants executed for each of 18 unions. The holdout's exact
output is 1899. See [raw measurements](compact-type-paired.csv).

Driver SHA-256: baseline
`15a828bac7290c9a628c7549be2d7d78d37a3e2c7c5c04803ee4ac450dc01508`;
compact
`bed5001ffefd6ed60ca01dd205ce76b2d2f864ef90b0a6318eb7675df13ee824`.
This checkpoints the patch as research evidence, not a change to the
compiler path. Validate tiny no-type inputs, duplicate exact names and
ordinary CLI before considering promotion. It measures compiler work,
not emitted application speed.

## Tiny-file non-regression gate: not promoted

The same two existing drivers were tested on four new files. Each
file used 32 randomized pairs of 32 fresh compiler invocations per
mode, pinned to CPU 1, plus two untimed warmup pairs. The timings
include startup, parse, lowering, and ELF writing. The paired
statistic is the median of candidate/baseline block ratios; the
one-sided 95% upper bound is from 10,000 paired-block bootstrap
resamples. The gate, set before measurements, required the upper
bound to be at most 1.00000 for **every** input.

| Input | Median wall ratio | Upper 95% bound | Median paired delta per invocation | Candidate wins |
| --- | ---: | ---: | ---: | ---: |
| No user types | 1.03591 | 1.06905 | +0.085 ms | 10/32 |
| Scalar helper | 1.02092 | 1.06940 | +0.071 ms | 13/32 |
| One struct | 1.02037 | 1.04188 | +0.056 ms | 13/32 |
| One struct and one union | 0.99978 | 1.01180 | −0.001 ms | 16/32 |

All emitted ELFs matched and returned 42. This is an end-to-end
difference, not a direct measurement of allocation cost. The all-input
candidate does not clear the guard; keep the existing compiler path.
A targeted fast path can be tested separately with fresh threshold
boundary workloads, rather than loosening this gate after seeing data.

Re-run with `compact_tiny_guard.py BASE DRIVER --cpu 1 --csv FILE`;
the [paired block data](compact-type-tiny.csv) is included.
The separate native `compact_type_controls.zag` imports the patched
codegen and directly exercises raw duplicate declarations, cross-kind
collisions, ordinal zero, exact case, missing names and an empty list.
Compiled with the candidate focused driver in `owned` mode, it
returned 0. This is focused compiler evidence, not normal CLI validation.
