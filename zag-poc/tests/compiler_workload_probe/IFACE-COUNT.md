# Resolve interface counts once on the frozen native declaration set

The legacy interface-count lookup is used even by ordinary scalar and struct
layout queries. On each lookup it builds a prefixed key and searches the
entire declaration array on a miss. This experiment changes only the four
method-count calls in x86 layout, not parser method-list/name/return APIs,
scanner and lowering call sites outside this file, or other targets.

Modes of a single focused source-to-ELF build:
- Default: legacy count authority.
- `iface-suffix`: no constructed key or empty-list result; same ordered
  search, matching a borrowed suffix with the exact source spelling.
- `iface-index`: one first-match table built after generic expansion.
  Even an arity-zero first marker blocks later duplicates. Key slices are
  borrowed from the declaration text; only backing entries are owned, and
  freed on both lowering exits before the declaration container.
- `iface-audit`: same suffix search with separate counters for calls,
  matching marker hits (including zero arity), and visited declarations.
  Counters tagged scan are wholly inside the x86 function pre-scan; the
  difference is all other calls at the four sites, not just body emission.
  Audit timings are excluded from comparative results.

Copy `iface_count_trial.zag` from this directory into
`zag-poc/selfhost/native/`. Apply `iface-count.patch` with
`git apply --unidiff-zero` from the repository root. Build
`selfhost/native/peephole_source_probe.zag` using the pinned checked-in seed
and `--no-analyze --no-foreground-cache --no-zagd`.
Run `iface_count_trial.py DRIVER --cpu 1 --pairs 4 --csv FILE`.
Timed runs include process startup, parsing, index build/free if any,
lowering and ELF output; do not include execution of the downstream smoke.
The standalone `iface_count_controls.zag` exercises reserved-prefix parsing,
case, nonfunction decoys, empty and nested suffixes, and duplicates including
first zero arity. No change to normal CLI, app runtime or Freedom.

## Results

Xeon Platinum 8573C CPU 1, four randomized measured triplets and one warmup
triplet per workload. Wall medians; reductions are medians of paired
fractional changes relative to legacy within each triplet.

| Compiler input | Legacy median | Suffix median | Indexed median | Indexed paired reduction | Indexed wins | Peak RSS legacy → index |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Parser / encoder | 20.23 s | 17.04 s | 14.43 s | 31.2% | 4/4 | 112.2 → 96.7 MiB |
| Pixel backend | 19.96 s | 16.78 s | 14.31 s | 27.0% | 4/4 | 114.7 → 98.8 MiB |

Suffix-only paired reductions were 15.9% and 16.7%; each won 3/4. Similar
peak RSS in suffix and index is consistent with avoiding legacy key/empty
list construction; this does not identify every allocation or prove a leak.
The native audit recorded 100704 and 103074 calls with zero marker matches,
walking 115003968 and 119462766 declaration positions respectively. The
pre-scan subset was 32694 and 33500 calls, respectively (37336548 and
38826500 declaration positions). These counts cover only the four
instrumented sites and do not claim that the inputs never use interface APIs.

All five real interface/aggregate binaries returned expected results and
were byte-identical across modes. Both compiler outputs matched byte-for-byte
across every mode and run; parser/encoder downstream smoke bytes also matched.
Synthetic native first-marker tests passed, including zero arity and
non-function decoys. Driver SHA-256
`8ec33ff3fa5254580650c4d5cce457a0f7da799b5779786267cca9abead7e727`.
Control SHA-256
`2820e5767c3338ec8f5576b69c5b9b3edb88518ad885fcbee35ec75a3e8358ae`.

This is a focused in-driver A/B with the same source compiler binary, not
a before/after full CLI bootstrap. Absolute times vary with machine load;
use pairs, not earlier experiment medians. Legacy mode still passes through
the trial dispatch. Production adoption requires a clean no-experiment
A/B and a larger interface-bearing holdout before claiming a default win.
