# Exact axis-staged Q16 ray tracing (scratch experiment)

**Result:** In this fixed scene, replacing repeated ray–box slab division
with exact cached axis intervals made both native programs faster. On
32 frames, paired gains were **2.575× Sylor** and **2.656× optimized C++**;
same-plan optimized C++ remained **4.211× faster**. No compiler feature,
syntax, default, production branch, or existing benchmark was changed.

## Reproduce

Supply an external output directory and an existing focused driver.
Rebuild that driver from the pinned compiler source using
[the source-route experiment](../compiler_workload_probe/SYLOR-SOURCE-ROUTES.md)
if needed. From any directory:

```sh
bash /path/to/zag-poc/tests/axis_slab_probe/build.sh \
    /tmp/sylor-ray-axis /absolute/path/to/source-driver
python /path/to/zag-poc/tests/axis_slab_probe/trial.py \
    --bindir /tmp/sylor-ray-axis --cpu 1
python /path/to/zag-poc/tests/axis_slab_probe/trial.py \
    --bindir /tmp/sylor-ray-axis --cpu 1 --csv /tmp/sylor-ray-axis/paired.csv --blocks 8
```

If the default checkout does not contain the historical standalone ray
pair, pass its pinned `zag-poc` source root as the third argument to
`build.sh`. Both source SHA-256s are checked before any fixture is
written. The output directory must be outside that source tree.
[Raw pairs](paired.csv) record the original eight-block run.

The generator pins the original historical Sylor and C++ workload bytes,
copies them into scratch, and only replaces the rendered frame loop (not
`--verify`). It additionally generates untimed per-ray trace builds;
never time these. Sylor uses the audited focused current-source driver,
SHA-256 `ce7fe6f1d1097fb9a0763c5cad91db2460dae6e7b528b1a92ab396375e7c17ca`,
from renamed main source `b287e04fe118595f577f877fae29f70bb87a8133`.
All five fixture builds used its verified AST bridge (`ast-subset`).
C++ used GCC 14.2.0 `-O3 -march=native -ffp-contract=off -std=c++20`.
This is neither a release seed result nor a rebuilt full CLI. The build logs driver, source, and binary identities.

## Algorithm, admission, and negatives

An axis test uses fixed Q16.16 arithmetic. Its origin and sphere slab
are constant inside a frame; direction depends only on X column or Y
row (Z constant). For each of the 8 spheres, compute 128 X intervals,
128 Y intervals, and one Z interval. Sort both original truncated
signed quotients, clamp to [1, 65,536,000], and pack `hi32|lo32` into
one i64 (empty = (1,0), parallel in-box = full interval). Each ray tests
`max(lo_x,lo_y,lo_z) <= min(hi_x,hi_y,hi_z,best_t)`. Dynamic best_t
remains a consumer-side input; ascending sphere order, strictly-closer
hit replacement, shading arithmetic, and checksum are unchanged.

This is a **pinned fixture admission**, not general runtime inference.
The immutable scene and camera formula establish divisors bounded by
65,536 in magnitude (zero has a parallel branch) and absolute
numerators at most 412,885 before Q16 left shift (product < 2^35).
Thus eager Y/Z evaluation cannot encounter the overflow/divide hazards
that general unchecked speculation could introduce. The original best
distance is positive and at most the global upper clamp. Scratch holds
one 16,448-byte table allocated once; all table entries are reassigned
per frame. This fixture can return exit 3 on scratch allocation failure
(or retain the allocator’s own failure behavior); it does not promise
legacy failure semantics under OOM. A compiler integration would need
legacy replay or already-admitted hard workspace. Nonseparable camera, moving or impure geometry, hostile
quotients, missing region extent, or a larger dynamic cutoff require
rejection/fallback by any future generalized transform. The generator
refuses an unreviewed source SHA. No claim that arbitrary new source
with those changes selects this plan.

Native tests cover zero direction inside and outside, both divisor
signs, exact t_enter hit versus t_enter−1 miss, empty interval,
upper clamp and negative interval. All four public goldens passed in all four binaries, as did
zero-frame rejection. The original (unstaged) `--verify` checks four
obligations in each binary; the separate native interval controls
exercise the staged helpers. Untimed trace variants emitted 65,536 exact
winner/distance/color tuples across the four executables, with trace
SHA-256 `842bfacef6162be88cd15f96871e24e086b9a8e8cd09d632ec9be6b527cdfbb4`.
The parent’s independent **model-only** renderer agreed over 524,288
per-ray tuples with the four goldens. Its dynamic early-exit baseline
counted 17,102,656 source Q16 slab divisions in 32 frames vs 130,560
in the staged model. These are source/model counts, not emitted IDIV
or measured instructions. The untruncated independent predicate
model also agreed over 655,360 comparisons per selected frame (0,
15, 127), including limits around exact t_enter.

## Native results

Xeon 8573C CPU 1, eight balanced serial four-way blocks per frame
count; wall time includes process startup, native rendering, entire
allocation and table build/destruction, and captured output. Each
timed invocation matched the exact golden. Ratios below are medians
of paired ratios, not ratios of absolute medians.

| Frames | Legacy Sylor | Staged Sylor | Legacy C++ | Staged C++ | Sylor staged gain | C++ staged gain | Staged C++ lead |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 12.470 ms | 6.462 ms | 6.668 ms | 5.112 ms | 1.981× (8/8) | 1.369× (7/8) | 1.376× |
| 32 | 368.897 ms | 140.737 ms | 86.707 ms | 34.790 ms | 2.575× (8/8) | 2.656× (8/8) | 4.211× |

The same mathematical plan speeds both compilers. C++ uses an
immutable sphere table where the historical Sylor source uses
comparison-chain accessors; no claim that the remaining cross-language
gap isolates code generation. Startup can matter for the one-frame
row. This scratch test does not establish a default performance floor.
