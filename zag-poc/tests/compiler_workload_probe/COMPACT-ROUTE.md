# Route compact type lists by finalized declaration count

Research only. Base compiler is unchanged. The candidate uses the
original struct/union scans below 384 expanded declarations and does
not allocate or populate compact lists there. It builds both lists on
larger inputs. A null descriptor selects legacy; a prepared empty list
answers absent directly. A direct native control verifies this
distinction, the inclusive boundary, duplicate first match, ordinal
zero, and case. It exited 0. The candidate does not fuse collection
with the interface visit; this isolates the threshold from that idea.

## Pilot and independent checks

The pilot compared the old unconditional prototype against the lean
baseline. For each source size (16, 48, 96, 192, 384), it independently
varied active type use and unused decl kind. At 192 the median ratio
was 1.017 for sparse, 0.901 for active, and 0.854 for type-dense.
At 384 all three favored the compact version (0.932, 0.859, 0.737).
That selected the conservative pilot cutoff of 384, not a claim that
every larger file benefits. The held-out boundary source differs from
the pilot and checks 383, 384 and 385 with three distinct shapes.

| Declarations | Scalar | Sparse | Mixed |
| --- | ---: | ---: | ---: |
| 383 | 1.137 | 1.266 | 1.050 |
| 384 | 0.995 | 1.011 | 0.905 |
| 385 | 0.989 | 1.008 | 0.888 |

Ratios are medians of six balanced paired timing blocks. All output
ELFs and runtime outputs matched. In both scalar and sparse 383 cases
the candidate lost all six pairs, even though it did not build lists.
This trial does not isolate the cause. It is not enough to delay
allocation; the fallback itself must remain cheap.

On the two large compiler inputs the candidate cut paired wall time by
44.77% (parser/encoder) and 46.34% (pixel) with three wins each, around
0.4 MiB more peak RSS, and byte-identical outputs and downstream smoke.

## Tiny gate and measurement calibration

Same four tiny programs, 32 pairs × 32 fresh invocations per mode and
file, 16 AB and 16 BA. Bootstrap is stratified by order. The strict
existing gate requires the one-sided 95% upper median ratio bound to be
at most 1.000 on every case; no noise correction or adjusted slack.

| Case | A/A upper bound | A/B median ratio | A/B upper bound |
| --- | ---: | ---: | ---: |
| No type | 1.05003 | 1.00429 | 1.02377 |
| Scalar | 1.04028 | 0.98557 | 1.01836 |
| Struct | 1.04477 | 0.98878 | 1.00959 |
| Mixed | 1.04599 | 1.02388 | 1.03588 |

Identical executable A/A failed to prove parity, so the tiny A/B result
is inconclusive, not evidence of degradation on every tiny file. The
threshold candidate is not promoted, independently of the tiny test,
because of the directional losses on two protected boundary inputs.

## Reproduction

Use the checked-in seed with the same flags as [the compact trial](COMPACT-TYPES.md)
on the baseline and on this patch (`git apply compact-type-route.patch`
at repo root using the file's full path). The patch is standalone
relative to the baseline, not stacked on the previous compact patch.
Pass both focused drivers and `--cpu 1 --csv FILE` to
`compact_route_boundary.py`; use `--balanced` for
`compact_tiny_guard.py` and `--pairs 3 --input parser-encoder --input pixel-backend`
for `compact_type_trial.py`. For the pilot use the *unconditional*
compact trial, not the routed candidate, with `compact_route_pilot.py`.
Driver SHA-256 baseline `15a828bac7290c9a628c7549be2d7d78d37a3e2c7c5c04803ee4ac450dc01508`;
routed `daba0ceafb10060e375d8f71e54e4b4e696ae471fe4a29951470acc57e7d335e`.
All times are focused Linux x86-64 source-to-ELF compile times. They
do not establish complete normal CLI bootstrap, speed of the resulting
apps, or a new C++ comparison.
