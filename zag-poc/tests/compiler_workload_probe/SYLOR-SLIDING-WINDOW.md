# Jacobi: reuse two reads, without assuming raw pointers are disjoint

This source-level native diagnostic follows the scalar C++ result from
[the f64 experiment](SYLOR-FP-REGIONS.md). It reuses the center and right
values as the next cell's left and center. At every row boundary it
resets from that row. With L=nx−2 interior cells, the native working plan
loads 2+3L grid values per row instead of 5L. Width 3 saves nothing.
Stores, visited cells, operation order and both passes' checksums stay
the same. The row values are not a separate algorithm for overlapping
buffers: replay is required there.

The fixture's exact two calls use live, independent allocations, one
each from malloc after bounded width/height validation. Each owns enough
space for the whole grid; reads include the halo, and there is no
intervening writer, volatile observation or call during a sweep. The
extra guard checks shape, alignment and nonwrapping, nonoverlapping
complete spans in positive signed address space. Touching spans are
legal. Numeric range tests do not establish memory liveness, readable
or writable capacity, ownership, or address provenance; the fixture
caller supplies those facts. A failed guard invokes the original scalar
cursor on the original valid caller domain. The C++ fallback has no
restrict promise, while the guarded fast leaf may use it after admission.

The induction invariant is left=S[y,x−1], center=S[y,x]. At x=1 the
one-time center/left preloads establish it. The loop loads right from
S[y,x+1] followed by north and south in original arithmetic order, emits
one unchanged store, then advances left=center, center=right. Disjoint
ranges and stable source mean earlier loads equal the substituted
loads. No FMA, reassociation, or skipped work. A raw-pointer type or
@realtime annotation alone cannot prove that. A language/AST admission
would need checked extent and lifetime evidence at both exact call
sites, or an independently established shared/unique span plus the
same proven loop shape. Existing ZIR origins identify values but do
not prove nonoverlap.

## Reproduce

Use the pinned [row fixtures](SYLOR-ROW-CURSORS.md), the original
focused [AST driver](SYLOR-SOURCE-ROUTES.md), and the isolated
[floating-point driver](SYLOR-FP-REGIONS.md). This is not an actual
compiler transformation, CLI bootstrap, or new default. Run
`bash sylor_window_run.sh OUT ROW_FIXTURES MAIN_ZAG_POC BASE_DRIVER FP_ZAG_POC FP_DRIVER CPU`.
The generator replaces only exact cursor kernel bodies. The driver
A/B separates rolling reuse from prior expression-local register
residency. Both languages get the same guarded rolling plan; the C++
comparators are GCC 14.2 scalar optimized and all optimizations allowed.

The native Sylor control tests same allocation overlap at offsets
including zero, ±1, ±row and ±(N−1), and both adjacent full spans;
compares the full backing bytes to replay; and checks numeric admission
against null/misaligned addresses and endpoint overflow without
dereferencing invalid synthetic addresses. An isolated mutant forcibly
rolls the same in-place 4×3 grid: correct replay produces [4, 0.5],
while the unguarded window produces [4, 1]. The real call rejects it.

## Evidence and decision

All eight native forms matched 80 independently computed complete grids
(640 comparisons). Each Sylor driver passed 10 numeric guard fixtures,
the in-place mutant, and 504 full-backing comparisons against replay.
Both drivers compiled through the verified AST bridge. Checks cover
finite seeded/dyadic grids, actual aliases and boundary/halo preservation,
not all floating bit patterns or unrestricted foreign callers.

| Successful inner backedge | Static instructions | Grid loads | Explicit frame references | Push/pop | GPR/XMM MOVQ |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cursor (legacy) | 87 | 5 | 20 | 14 | 18 |
| Admitted window (legacy) | 88 | 3 | 24 | 14 | 18 |
| Cursor (FP region) | 65 | 5 | 20 | 6 | 10 |
| Admitted window (FP region) | 66 | 3 | 24 | 6 | 10 |

In the FP-region window, the body stores and reloads the incoming
right neighbor via `rbp-0x90`, and forwards `c→left` and `right→c`
through stack homes `rbp-0x80/-0x88`. So the additional FP states
cross statement and loop boundaries that the earlier expression
island deliberately does not cover. This is a static causal
diagnostic, not a measurement of retired traffic or cache misses.

Sixteen balanced eight-way blocks per shape, CPU 1, exact stdout in
every timed invocation; process launch, full sweep, guard, checksum,
and printing included. Ratios below are medians of paired ratios, with
values under 1.0 denoting a slowdown for rolling.

| Shape | Legacy rolling gain | FP-region rolling gain | Scalar C++ rolling gain | Optimized cursor C++ lead over Sylor rolling FP-region |
| --- | ---: | ---: | ---: | ---: |
| 3×1024×401 | 1.043× | 0.958× (7/16) | 0.908× | 1.383× |
| 256×256×200 | 0.952× | 0.959× (5/16) | 0.832× | 7.411× |
| 263×257×257 | 1.067× | 0.864× (2/16) | 0.853× | 7.097× |
| 679×511×31, seeded | 0.945× | 0.977× (7/16) | 0.852× | 4.174× |

An earlier seven-way pilot also found no durable win; on the seeded
wide case the region gain was 1.025× (7/14), so that difference is
inconclusive. The matched rolling C++ scalar and all-opts references
remain separate in the [raw final pairs](sylor-window-paired.csv).
Optimized C++ cursor can vectorize the success path; the explicit
rolling rewrite's successful path was visibly scalar, even with
vectorization enabled (its packed instructions were in replay).
Do not compare only to the slower forced plan.

Reject promotion: no protected speed floor established, and better
arithmetic/load counts did not remove machine work. A separate
compiler trial should carry the two typed values across the actual
backedge without frame traffic, keeping the disjointness/extent
contract and checking scalar replay and optimized cursor controls.
