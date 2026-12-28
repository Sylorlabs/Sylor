# Structural refusal for the existing Sylor stencil schedule

Scope is the **ordinary source-derived research plan** published at
`0fe913e961c8de292decafc40e8523338f1f46d8`, evidence under
`zag-poc/tests/native_stencil_source_plan_probe`, verified using Sylor
source `b287e04fe118595f577f877fae29f70bb87a8133`. The original source,
generator, native artifacts, runtime defaults, and timed evidence were
not changed or executed in this follow-up. This is **a geometry-only
refusal/screen**, not a performance floor.

## Exactly what the counts mean

Keep the original runtime admissions: square dimensions 4..512, steps
1..24, one final interior point, radius R 0 or 1; other requests already
take the full algorithm. With L=N-2 and query coordinate q in [1,L],
one interior span has length
`s(q,r)=1+min(r,q-1)+min(r,L-q)`. Let `A_k=s(x,kR)*s(y,kR)`.
The full update count is `F=T*L²`; selected count is exactly
`C=sum(A_k,k=0..T-1)`. These rectangles are the ones actually emitted,
not Manhattan diamonds or a claim of minimal work. The initial range
uses radius TR and clips to [0,N-1] instead; the model separately counts
initial geometry, interior decodes, and boundary stores. Both modes
still read the exact same full file and allocate the original two
full-size qword buffers.

Use integer test `100*C <= (100-floor)*F`. For the allowed ranges
`F<=6,242,400` and multiplication by 100 stays signed i32. The stock
criterion is independent of the proof that the schedule is correct.

* Exact count costs at most 24 clipped areas. If R=0, C=T.
* One-bin upper `U0=min(T*A_(T-1), T*(4*T*T-1)/3)` for R=1. The
  second expression sums the unclipped sequence (2k+1)². For R=0
  the upper is exact T.
* Two-bin upper `U2=min(U0,h*A_(h-1)+(T-h)*A_(T-1))` with
  `h=floor(T/2)`, omitting the first term when h=0. Lower
  `L2=h+(T-h)*A_h`. Monotonic A proves `L2 <= C <= U2 <= U0 <= F`.
* Refuse immediately if the lower misses the floor. The upper can prove
  the floor without summation; to keep the same exact decision policy
  on ambiguous cases, sum those at most 24 terms. A conservative no-loop
  choice can simply refuse every ambiguous case. Choose deliberately:
  if all dimensions and demand are fixed at compilation, evaluate the
  exact sum once there and impose no per-execution count.

## Reproduced boundary examples

| Shape | Full→selected updates | Saved | Full→selected file-interior decodes |
| --- | ---: | ---: | ---: |
| N4 T24 at (1,1), radius1 | 96→93 | 3.125% | 4→4 |
| N4 T1 at (1,1), radius1 | 4→1 | 75% | 4→4 |
| N9 T24 at (4,4), radius1 | 1176→1064 | 9.524% | 49→49 |
| N6 T2 at (2,2), radius0 | 32→2 | 93.75% | 16→1 |
| N24 T24 at (1,1), radius1 | 11616→4763 | 58.996% | 484→484 |
| N256 T24 at (128,128), radius1 | 1548384→18424 | 98.810% | 64516→2401 |
| N256 T24 at (2,253), radius1 | 1548384→5521 | 99.643% | 64516→676 |

The N4 T24 example still adds four clipping helper calls at init and four
per step: 100 actual emitted calls along the selected path, just to save
three updates. For the archived `cross-plan` ELF
`5794f2bde7c951a4d3187a68d7b05fb940939d0fa819c427bc0dc390b58f7d0c`,
the min/max entries are 0x401e34 and 0x401ec4; every helper branch path has
27 emitted instructions, plus its call. The init calls are at 0x401287,
0x40132a, 0x4013a9, 0x40144c and the update-cycle calls at 0x4019f0,
0x401a6f, 0x401aca, 0x401b49. Inspect this exact flat ELF via
`objdump -D -b binary -m i386:x86-64 --adjust-vma=0x400000 cross-plan`.
That is 2,800 statically counted call/helper instructions for this
shape, not a retired instruction counter, CPU-cycle estimate, or a
claim that a real measurement regressed. Even the 75% example only
saves three updates, then calls eight helpers. A relative threshold
alone does not capture absolute work, vectorization, memory traffic,
working-set changes, startup, or policy overhead.

## Geometry census

The code exhausts coordinates by reflection and by capping nearest
edge distance at 24; multiplicities reconstruct all actual positions.
The full range has 1,064,331,216 equally counted geometric tuples per
radius (not an input-frequency or popularity model). Small N4–32,
226,896 tuples, is useful to see behavior that gets statistically
buried when every coordinate in N512 is counted equally.

Radius1, percentage refused as proof not established:

| Logical updates must fall by | Exact, full | Two-bin upper, full | Exact, N4–32 | One-bin upper, N4–32 | Two-bin upper, N4–32 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 25% | .00052% | .00324% | 2.43% | 29.54% | 15.13% |
| 50% | .00409% | .00971% | 18.75% | 43.26% | 37.48% |
| 75% | .01875% | .03109% | 48.50% | 60.37% | 58.25% |
| 90% | .09643% | .13094% | 71.36% | 75.88% | 75.11% |

At 50%, two bounds leave 93,722 full-range tuples (0.00881%) and
75,434 small tuples (33.25%) undecided; exact summation closes those.
The bound cannot falsely certify the work reduction. Rejecting
ambiguous tuples, however, does refuse valid opportunities (e.g.,
N24/T24 corner clears exact 50% with 4,763 updates but U2=7,536).

**Recommendation:** Keep default stock. Use two-bin bounds as a cheap,
explicit research screen and exact counts for offline case selection and
ambiguous-policy validation. Do not add runtime selection just because
a work threshold passes. For a future timing pilot, predeclare tiny,
weak, moderate clipped, large, and forced-stock cases; record absolute
saved work and selection setup separately, then measure the actual
selected/fallback path on identical observations. The generated
artifact's full-schedule fallback changes its helper ABI and control
flow relative to the original source, so even proven algorithm fallback
does not establish identical stock timing.

```sh
python3 -B geometry.py             # stdlib-only exact examples
OPENBLAS_NUM_THREADS=1 python3 -B geometry.py --census > replay.json
cmp results.json replay.json       # census uses NumPy integer arithmetic
```
