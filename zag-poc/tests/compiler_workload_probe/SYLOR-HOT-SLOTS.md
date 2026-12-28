# Do the loop's work in the registers already saved

Source-built row-cursor Jacobi does not run out of registers before the loop.
It uses the three callee-save assignments on the synthetic zero/error slot
and the original source and destination arguments. The original arguments
feed row-base setup but are not read on the inner backedge. The allocator
takes the first three eligible stack slots in the whole function; it pays
no attention to repeated loop work. There is no frame-address LEA in this
leaf, so loosening the alias rules would not fix it.

Measured from the previous source-built executable, the inner backedge had
20 explicit frame references: current cursor 6, above/below/destination
3 each, end address 1, center and neighbor-sum temporaries 2 each. It also
had 14 push/pop instructions and 18 GPR-to/from-XMM bit moves. These are
different kinds of work. Assigning stack homes to GPRs does not by itself
keep floating-point arithmetic in XMM or eliminate operand-stack traffic.

## Isolated intervention

The companion builder grafts a bounded order-only policy into a copy of
the exact allocator used by the focused current-source driver. It leaves
register count, registers, frame layout, spill handling, alias screening,
prologue/epilogue, and the source programs unchanged between modes. In
a small compiler-emitted leaf without addressable frame homes, score
aligned, whole-word frame accesses by the lexical coverage of earlier-label
unconditional backedges: base weight 1, then 16 and 256 for nesting. Keep
encounter order on ties. Backedge nesting is a capped ranking heuristic,
not a CFG correctness proof or runtime profile.

This experimental ranking accepts only the inspected ordinary scalar
opcodes. Calls, frame addresses, partial/overlapping accesses, x87, unknown
implicit clobbers, existing uses of the register pool, or bounds violations
retain first-fit. It does not try to prove aliasing for arbitrary native
assembly or broaden upstream's eligibility: it relies on the compiler's
existing private-frame invariant and tests the selected leaves directly.
No ordinary CLI/default is modified.

## Reproduce

On detached Sylor main `b287e04fe118595f577f877fae29f70bb87a8133`, run
`python3 sylor_hot_slot_build.py PATH/selfhost/native`. Compile
`selfhost/native/research_hot_slot_driver.syl` with that checkout's exact
seed `znc --no-zagd --no-analyze --no-foreground-cache`. Invoke the driver
as `DRIVER INPUT OUTPUT l` (legacy) and `DRIVER INPUT OUTPUT h` (hot). Use the
indexed, i64 indexed, and cursor stencil sources from
[the same-work row address study](SYLOR-ROW-CURSORS.md) with suffixes
`{indexed,wide,cursor}-{perf,grid}-{legacy,hot}`, and its original
`{indexed,cursor}-perf-cpp` binaries. Build the source-route scalar, ray
and simple direct-ZIR addition holdouts as `{loop,ray,direct}-{legacy,hot}`.
The seed's native `==` on the argument slice did not compare contents in a
standalone reproduction; the exact one-byte selector avoids that ambiguity.

Copy `sylor_hot_slot_controls.syl` next to the temporary generated driver
as `research_hot_slot_controls.syl`, build with the same seed/flags, and
run (expected exit 0). The unit covers lexical ranking with a stable tie,
no loop, a call, frame LEA, x87, partial store, CPUID, unaligned whole word,
pool use, bare frame-base use, and a slot outside the frame. Use
`sylor_hot_slot_trial.py OUT --cpu 1 --csv RUN.csv` for full-grid oracles
and paired timings; `sylor_hot_slot_disasm.py` for static loop work; and
`sylor_hot_slot_abi.py` for extracted native leaf SysV tests (GCC).

## What changed in native code

The legacy mode emitted byte-identical files to the independently built
unmodified source-driver for all nine inputs (six stencil executables,
scalar recurrence, ray tracer, direct-ZIR addition). The experimental
mode left the three independent non-stencil executable files byte-identical.
The six stencil timed/grid sources used the verified AST bridge. Driver
SHA-256: `9bf61684f60dc0946ad9a0fb2d27f7880f9450b40b570a9d1caad75a1cb78853`.

| Same input | Instructions on successful inner backedge | Explicit frame references | Push/pop | GPR/XMM transfers |
| --- | ---: | ---: | ---: | ---: |
| Indexed i32 | 185 → 171 | 20 → 8 | 24 → 16 | 18 → 18 |
| Indexed i64 | 138 → 122 | 20 → 8 | 26 → 16 | 18 → 18 |
| Row cursor | 87 → 85 | 20 → 8 | 14 → 12 | 18 → 18 |

The i32/i64 variants still have six address multiplies; the row-cursor
variant still has none. The four scalar floating-point additions and
two multiplies are unchanged. Counts are static, not measured retirement.
For cursor, promotion removes frame references for current, above and
below cursors. Other frame use is unchanged; rank did not suddenly make
four cursors, bound, and floating-point temporaries share three registers.

All 80 independent full grids matched in each of six forms (480
comparisons). A host harness separately called exact extracted leaf
bytes on 40 grids for each of six forms, checking every cell and
all six preserved SysV registers (240 calls). All 11 ranking controls
passed. No evidence of a standard CLI or full compiler fixed point.

## Timings and decision

Xeon 8573C CPU 1; randomized balanced 12 three-way blocks per stencil
shape; identical checksum each run; optimized C++ uses the matching
layout, GCC 14.2 `-O3 -march=native -ffp-contract=off -std=c++20`.
Times include process setup, initialization, every cell, checksum and
printing. Ratios are medians of paired ratios, not ratios of medians.

| Input shape | Original indexed speedup | Same row-cursor speedup | Optimized C++ lead with cursor |
| --- | ---: | ---: | ---: |
| 256×256×200 | 1.062× (8/12) | 1.088× (10/12) | 7.064× |
| 263×257×257 | 1.079× (10/12) | 1.042× (10/12) | 8.579× |
| 679×511×31, seeded | 1.063× (9/12) | 1.130× (11/12) | 4.775× |

Tiny startup pairs split 6/12 in both input layouts. Byte-identical
holdouts produced apparent 1.001× scalar and 0.963× ray medians on 18
pairs apiece, a useful reminder of timing noise rather than a codegen
regression. The strict protected performance floor is not established.
[Raw timings](sylor-hot-slot-paired.csv) are retained, and default
selection is untouched.

This answers a causal question: three existing registers were spent on
cold slots. Reassignment eliminates 60% of the frame references, but
only about 4–13% of elapsed cursor time. A better next experiment than
tuning the rank weights is to preserve typed floating-point temporaries
in XMM and address induction in GPR across the actual loop, with checked
edge and clobber facts and a scalar optimized C++ control. Compare those
two changes separately on unchanged source before enabling either.
