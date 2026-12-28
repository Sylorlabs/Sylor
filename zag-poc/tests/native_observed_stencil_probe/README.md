# One checked observation, not every stencil cell

Ordinary Sylor plus optimized C++ control, pinned Sylor
`b287e04fe118595f577f877fae29f70bb87a8133` checked-in compiler.
This is a bounded **source-level** candidate, not automatic compiler
selection, broad language competitiveness, or a default decision.

An input file supplies genuine runtime unsigned 16-bit values over an
(N\times N) grid. Edges are fixed zero from time zero (file boundary
values are deliberately ignored). Each interior update is exact
`(4*c + l + r + u + d) / 8`, with integer division and maximum
nonnegative numerator 524,280. The legalized observation is a single
interior point after (1le Tle24), not a full-buffer checksum, arbitrary
export or multiple point requests. Only private bounded storage is
used; n (3..512), byte lengths and point bounds are validated first.
Treat successful workspace allocation as an admission condition;
results do not prove identical allocation-failure effects or equivalent
latency for missing/oversized files. Full/multiple/edge/T0 requests
and exact zero-benefit 3×3 are refused by the sparse mode, not silently
treated as single-output.

Both modes reuse exactly two disjoint ping-pong buffers, swap after
every step and initialize only the first interior and both fixed
boundaries. The strict baseline evaluates every legal interior cell
up to T and observes **the same final point** in the timed run.
The selected mode initializes only its clipped initial rectangle and
updates the clipped square of radius (r=T-s) for each stage s.
Every predecessor lies in the previous square of radius (r+1)
or on an initialized immutable zero edge. A reused buffer's stale
interior is never a demanded predecessor. Order within each point's
formula and all dependencies remain unchanged. These are conservative
squares, not the smaller Manhattan diamonds. The east-omission
mutant is a separate diagnostic kernel, never timed.

The stock ordinary Sylor `*u16` lowering uses qword stride, so
corrected Sylor uses **explicit i64 word workspace** for bounded
logical u16 values. A preliminary wrong-width build was not executed;
do not use it. The machine verifier confirms both corrected allocations
use (8cdot wcdot h) bytes and reads/stores at the actual qword stride.
GCC 14.2.0 `-O3 -march=native -flto` emits a matched word-storage
control and a separately labelled practical packed-u16 control in
one executable. Both have real vector arithmetic/shift loops in
the tested machine image. Sylor's ordinary hot update retains an
`idiv` by 8. These are observed instructions, not retired counts or
a stand-alone proof of how much each costs.

## Exact correctness and work

326 native invocations cover 46 independently checked one-point
fixtures in strict Sylor and word/packed optimized GCC, including
variable data, edge clipping, even/odd layers and u16 maxima. Other
checks compare complete grids and two-point outputs on each full
baseline against an independent Python oracle, plus explicit sparse
refusal, bad input extent, and wrong-neighbor controls. With only
initial (11,8)=512 in a 16×16 grid, after three steps at (8,8) the
correct output is 1; each actual wrong-east executable path outputs
0. Correct maximum checks include 65535 at a 5×5 center after one
step and 49151 near two zero edges. The weak 9×9 screened case returns
the same value but updates 1,064 versus 1,176 cells; no tiny timing
or general floor claim.

| 256×256, T24 case | Exact answer | Full→cone cell updates | Full→cone initial interior decodes | Full→cone row spans |
| --- | ---: | ---: | ---: | ---: |
| Center (128,128), arithmetic data | 22,852 | 1,548,384 → 18,424 | 64,516 → 2,401 | 6,096 → 576 |
| Near edge (2,253), seeded varied data | 11,750 | 1,548,384 → 5,521 | 64,516 → 676 | 6,096 → 323 |

Source geometry counts are independent of timing and not CPU counters.
The full file read remains charged; both timed fixture files contain
131,072 bytes. See `verification.json` for source/input pins, boundary
setup, exact work counts and holdouts.

## One setup-inclusive same-observation comparison

CPU7 Xeon Platinum 8573C; one 144-process campaign, 12 balanced paired
blocks across six role flags for each of the two large shapes. Every
run checks the exact observation. Wall includes fresh process startup,
file read, allocations, initial decode and boundary setup, all T stages,
single observation, and release. It is **not isolated kernel time**,
and C++ and Sylor startup/input routines differ. Paired ratios are
separate from the displayed marginal wall medians; lower is faster.

| Mode | Center wall ms | Clipped wall ms |
| --- | ---: | ---: |
| Sylor full → cone | 20.18 → 1.87 | 20.22 → 0.58 |
| GCC word full → cone | 3.28 → 1.85 | 2.98 → 2.02 |
| GCC packed full → cone | 2.59 → 2.26 | 2.18 → 1.85 |

Paired cone/full wall: Sylor .090 [0.043,0.103] center and .030
[0.029,0.081] near edge; GCC word .591/.652, packed .812/.739
(approximate 90% resampling intervals in results). At full work GCC
word remains 7.14× and 6.67× faster in actual paired wall; GCC's SIMD
versus the Sylor scalar division is evidence of one mechanism.
Matched cone/word comparisons are inconclusive at center (Sylor/GCC
.915 [0.657,1.508]), and the near-edge process ratio favors Sylor
(.448 [0.370,0.587]), not proof its inner kernel is faster. Packed
same-cone comparisons likewise center .784 [0.658,1.123] and
near-edge .500 [0.242,0.744]. No projection floor for other regimes,
no claim for normal Sylor and full-field observability, no default.

The original campaign finished all valid samples before its report
formatter failed due to a shadowed variable. `results.json` was
computed with the repaired reader from the **identical original
paired.csv** (SHA `29d14d2a78338271d91f10fba9970112b60c6490881f32fb05b71063304561b1`);
no second timing campaign. The `--from-captured` path validates and
summarizes raw rows without invoking a measured binary.

## Reproduce

Set `PIN` to the exact pinned Sylor `zag-poc` directory and choose
fresh scratch paths outside the checkout. Binaries and data are
generated; none are packaged.

```sh
python3 -B build.py "$PIN" "$WORK" --cpu 2
python3 -B machine.py "$WORK"
python3 -B verify.py "$WORK" "$VERIFIED" --cpu 2
python3 -B measure.py "$WORK" "$VERIFIED" "$RESULTS" --cpu 7
```

Use available pinned CPUs. Machine verifier is exact-binary and
refuses a changed emitter/toolchain; audit new artifacts rather than
bypassing its hashes. Broadening beyond these tests would need a
checked observation/effects and no-trap proof and a distinct
profitability gate; don't turn on sparse execution for general outputs.
