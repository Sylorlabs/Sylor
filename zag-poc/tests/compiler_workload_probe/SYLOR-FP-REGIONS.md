# Keep a checked f64 expression in one register domain

On pinned renamed main `b287e04fe118595f577f877fae29f70bb87a8133`,
`cg_lower_bin_float` represents every interior binary64 result as an
ordinary CPU-stack word. Each operator pops two words, moves their bits
into XMM0/XMM1, uses one scalar SSE operation, then transfers the result
back. Many of those values never cross a statement, call or ABI boundary.
The RHS at the next internal node does not need the first operation's
result in a GPR or in memory.

This experiment gives a bounded, typed AST expression an XMM result
convention internally, while preserving the caller's original
GPR/stack convention at the root. The analysis computes the number of
required registers in *left-first* evaluation order. A leaf needs one;
a node needs max(left, 1 + right). It uses XMM4–7, existing scalar
SSE2 opcodes, no new vector register allocator or data layout, and no
new loads. Reject roots with no intermediate to retain, wrong types,
unknown operations or leaves, address/control effects, restricted compiler
modes, or excessive depth/register pressure. A rejected parent uses the
legacy route; an independently admissible child may still be an island.

Admitted leaves are binary64 local slots or literals, or unchecked
eight-byte raw accesses with a small, call-free integer address shape.
The leaf still uses the compiler's original atom lowering and memory
width. No ordering, associative transforms, contraction, stride changes,
alias assumptions, comparison semantics, global reuse, or speculation.
A left or right operand can be any binary64 bit pattern. There are no live
XMM values across calls or statements. Scalar writers are visible to the
vector allocator; reserving XMM4–7 can shrink its virtual pool in mixed
programs. This has not been promoted to ordinary/default compilation.

## Reproduce

Use a detached worktree at the pin. From the research checkout, run
`python3 sylor_fp_build.py SOURCE/zag-poc/selfhost/native/ncodegen.syl NEW`.
Use NEW as the detached checkout's `selfhost/native/ncodegen.syl` and
the same [focused driver](SYLOR-SOURCE-ROUTES.md) and seed/flags for the
legacy and experimental builds. The helper verifies the source SHA.
The original stencil source is the historical benchmark used in
[the scorecard](SYLOR-RUNTIME.md) (rename the suffix only). The explicitly
labelled cursor and full-grid fixtures are from
[the row-address study](SYLOR-ROW-CURSORS.md). The same pinned source goes
to both Sylor drivers; the C++ scalar reference additionally disables
GCC loop and SLP vectorization, retaining `-O3 -march=native
-ffp-contract=off -fno-fast-math`. Keep optimized native C++ with
vectorization allowed as a separate yardstick.

Build `sylor_fp_bits.syl` and run both native files through
`sylor_fp_bits.py BASELINE CANDIDATE`. It extracts the leaf and runs
same-host raw-bit and final MXCSR-status comparisons using a C ABI
wrapper. All SSE traps are masked even when sNaN, overflow, underflow,
and rounding controls are present. This is not a proof of unmasked traps
or every input. Build `sylor_fp_refusals.syl` for no-island byte identity;
`sylor_fp_effects.syl` checks observable ordering across a legacy call
with an admitted child. Compiler modes outside the focused executable
driver were reviewed but are not validated by these binaries.
The [biquad](sylor_fp_biquad.md) tests meaningfully different recurring
state with full sample and terminal-state checks. Use
`sylor_fp_trial.py OUT --cpu 1 --csv RUN.csv`, with its explicit
filename conventions, for balanced timed pairs.

## What the scalar C++ control already does less

In the original GCC 14.2 scalar executable, the two-cell successful
backedge of `_ZL11jacobi_stepPKdPdii` has 22 instructions: 12 scalar FP
arithmetic operations, two scalar loads, two register moves, two scalar
stores, and four index/control instructions. Four of its FP arithmetic
operations consume a memory operand. Thus it reads only six grid values
per two cells (three per cell), and does no stack traffic on that
backedge. VEX-prefixed **SD** arithmetic is still scalar. Two remembered
center-row samples become the next centers/left neighbors; only the new
right sample and the two other rows are read each cell. The XMM island
does not implement that reuse: it retains each source leaf load.

A candidate to test next is a separately checked sliding row window:
prove disjoint extents for the whole sweep, stable affine indexing,
no overflow, complete readable halo, and no intervening observer or
write to the source. Reset the carries per row, preserve the tail,
and keep the original left/right arithmetic order when NaN payloads
are observable. Give optimized C++ the same plan. The scalar C++
comparison isolates a structural work reduction that remains even
with packed arithmetic disabled.

## Native result

Source driver: legacy `ce7fe6f1d1097fb9a0763c5cad91db2460dae6e7b528b1a92ab396375e7c17ca`;
island `dfb52561664a876d6854c1b08d3ddf55fa4e7c843e810125e5e8d3d4aa564f88`.
Run the end-to-end suite with
`bash sylor_fp_run.sh OUT BASE_CHECKOUT EXP_CHECKOUT LEGACY_DRIVER REGION_DRIVER 1`.
The control, stencil, and biquad selected the verified AST bridge, not the
direct-ZIR route. Simple addition remained direct ZIR with identical output
bytes. The separate scalar integer, ray, and no-island fixtures also
compiled to byte-identical executables. A call-parent control changed
code in the eligible child, preserved the return value and performed the
observable write in the original order.

| Same source, before → after | Static backedge instructions | GPR/XMM MOVQ | Push/pop | Explicit RBP references |
| --- | ---: | ---: | ---: | ---: |
| Original indexed stencil | 185 → 163 | 18 → 10 | 24 → 16 | 20 → 20 |
| Diagnostic row cursor | 87 → 65 | 18 → 10 | 14 → 6 | 20 → 20 |
| Biquad | 107 → 79 | 27 → 15 | 14 → 6 | 21 → 22 |

These are static counts, not measured retirements. Both stencil forms
retain four additions/two multiplies and unchanged memory order. The
indexed addresses still have six per-cell multiplies; cursor still
has none. The source-native bit control has unchanged FP operation
counts and went from 45 to 29 MOVQ. It passed 2,784 exact bit/status
checks including rounding modes, FTZ/DAZ, NaNs, overlapping buffers,
and masked floating-point exceptions. Eight executables matched 80
independently calculated full grids (640 comparisons). Four separately
called stencil leaf binaries passed 40 native sweeps each, checking
all six SysV preserved registers, unchanged input, and every output
cell. Three independent biquad executables matched 25 exact sample and
terminal-state oracles each and six invalid invocations each. Larger
timed stencil CLI runs checked the printed checksums; timed biquads
checked every emitted sample and state bit.

## Timings and decision

Xeon 8573C CPU 1, GCC 14.2, balanced position, medians of paired
ratios. The first table is complete CLI time including startup, setup,
and output. Sixteen blocks per stencil shape, 12 per biquad shape.
The tiny fixtures are startup dominated and not a performance floor.

| Same source | Gain vs legacy Sylor | Lead of scalar optimized C++ | Lead of optimized C++ with vectorization allowed |
| --- | ---: | ---: | ---: |
| Indexed 256×256×200 | 1.157× (12/16) | 8.438× | 14.733× |
| Indexed 263×257×257 | 1.099× (12/16) | 9.184× | 15.390× |
| Diagnostic cursor 679×511×31, seeded | 1.314× (16/16) | 3.894× | 4.127× |
| Biquad 524,288 samples, CLI | 1.093× (9/12) | 1.050×; near tie | not separately measured |

The [CLI pairs](sylor-fp-paired.csv) include the tiny cases, which
are too noisy to interpret. The in-process biquad is a separate
measurement: `sylor_fp_biquad_leaf.py OUT/biquad-legacy
OUT/biquad-region --cpu 1 --csv LEAF.csv` calls the extracted
native leaves and the same C++ function in a standalone shared library.
Input generation, process setup, destination poisoning and full
output/state equality are outside the timing. The independent review
caught that a reused destination could hide a missed write. The final
run poisons it before every call, so every implementation must produce
every required byte. Across 65,537, 524,288, and 1,048,573 samples,
the paired gain was **1.323×, 1.476×, and 1.286×** (21/24, 21/24,
24/24); scalar optimized C++ remained **1.89×, 1.95×, and 1.99×**
faster. Each call (including ctypes dispatch) matched the independent
full output and state oracle. [Raw leaf pairs](sylor-fp-biquad-leaf-paired.csv).

This is evidence that eliminating a representation round trip helps on
different workloads, not a general non-regression result. No default
changed. The checked and mixed-vector modes, full CLI/bootstrap, and
protected floor remain unverified. Test reuse of stencil neighbors
next, separately from any fuller FP register allocator.
