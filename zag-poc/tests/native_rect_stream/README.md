# RectStream: checked ordered lane-product regions

**Research prototype, not normal Sylor selection.** Pinned actual source
b287e04fe118595f577f877fae29f70bb87a8133 and seed SHA
498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef.
Historical ordinary Jacobi function from benchmark (same function body
in all original fixtures, separately renamed/equivalent alternate
weights/order cases). The current-source focused AST driver produces
actual raw machine records independently matching the pristine source
driver. Proof-generated physical Instr records consumed by actual
stock regalloc, optimizer, peephole, x86 encoder and ELF writer.
No external C routine inserted, no hand assembly spliced into runtime
executables, no skipped output cells, no special checksum optimization.
The old full function remains as fallback, exact closed call sites
redirect to admitted fast leaf; every other selected record byte-for-byte
identical. This is not general AST-to-ZIR admission, rebuilt default
compiler or Freedom selection.

## Architecture and scope

Private rectangular stream binds owner/span, typed induction and
effective byte stride, exact write domain and ordered expression DAG
rather than rebuild index arithmetic or materialize per-operation
stack homes. Typed AST JSON diagnostic is incomplete, so additionally
bind exact complete source fixture SHA, pristine raw stream equality
against fresh actual lowering, normalized raw body digest, exact
argument homes, closed call sites. Alpha-normalize unique lexical
bindings, reject shadowing, select exact normalized loop shape
(not function name), independently derive ordered typed f64 load/SSA
expression from original indexed syntax. Extract bounded affine offsets
as coefficients (row y*nx, nx, x, constant); require exact one write
per interior cell, cross footprint, known effect-free leaf, 5 exact
loads, only add/multiply with finite power-of-two constants, one-use
local values, no calls. Physical register demand computed directly in
ordered traversals; fail if budget exceeded. The alternate source
swaps neighbor operand order and changes weights; expression/constant
allocation comes from that actual AST. Original/alpha renamed fixtures
yield byte-identical raw and all selected streams and ELFs.

Known live, initialized, ordinary stable source and writable destination
extents in these closed programs only. Both grids prove initialized
halos. Bounded dimensions [3,4096], valid i32 indices and max byte
span 134,217,728. Guard checks both pointer bases and range
nonwrap in positive signed-address space, 8-byte alignment and
disjoint complete spans (touching allowed). It does not prove validity,
physical aliasing, initialization, lifetime or absence of observers
without the exact private caller premise. Overlap/misalignment
(valid x86 inputs only) tail-jump to original function with original
args before touching memory. Malformed pointers not executed.
No calls/volatile/MMIO/external stores, no general checked/sanitized
lowering claim. First candidate assumes unmodified host AVX2/OS state
in explicitly qualified focused binaries (both 128/256 use VEX); no
portable CPUID dispatch yet. All exceptions masked; preserve lane
operand direction and arithmetic order, no FMA/reassoc. Packed
operation chronology cannot preserve unmasked FP trap/store ordering.
All used upper halves cleared by VEX128 zero at return. Register-only
rank of two/4 independent lanes: 4 cursors, stride, rows, remaining
columns; left/right/north/south read spans inside real halo, exact
scalar tail uses one low lane from exact 8-byte memory load and a
zero/high inactive lane in VEX128, no overread or overwrite.
Separate legacy-SSE register-only scalar candidate v1, v2, v4.
The source guard, exact native ABI and type premises remain scoped;
only allowed five variant original-source fixtures plus renamed control.

## Correctness checks

132 independently replayed complete finite grids (792 full native
comparisons across 4 Sylor and 2 C++ roles); 504 real raw-backing
fixtures, 2,016 native comparisons, including random binary64 bits,
special values, distinct NaN payloads, left/right tail, odd widths,
adjacent/reverse separated spans, same/partial overlap fallback and
misaligned valid spans. Both untouched halos and all surrounding
source/destination bytes compared. Alternate weights/order included.
Alpha rename additionally 192 native checks, all four ELFs exactly
identical to non-alpha corresponding binaries. 12 AST mutation refusals
and 9 numeric guard model cases (no bad pointer executions); independent
geometry model 8,772 shape×lane cases, 192,984 rows, 6,657,948 cells and
1,874,026 vector groups exact. No broad untrusted raw admission.
Guard-page and fenv differential uses exact audited *extracted* local
ELF code (separate C ABI wrapper, preserves internal rel32, only
allowed functions callable). 1,584 independent cases across 4 rounding
modes, FTZ/DAZ on and off, all exceptions masked, actual left/right
guard pages on both disjoint grids, random/finite/special bits.
4,752 candidate differentials with exact source, destination AND
sticky MXCSR exception flags. No unmasked traps or non-host ISA claim.
This is further evidence, not execution through normal CLI.

Actual emitted v4 successful group has **20 static instructions for
four cells** (5 per cell), 5 YMM loads, 1 YMM store, 4 vector adds,
2 vector multiplies, 6 scalar cursor/control instructions plus
comparison/branch, no frame/stack/multiplied indices. v2 20 per two.
Stock focused actual original 185 instructions per scalar backedge
(6 addressing imul, 24 push/pop, 18 GPR/XMM transfers, 20 RBP refs,
six scalar FP arithmetic ops), not retired instruction counts.
No idiv in that exact unchecked leaf; earlier idiv observations
were other routes or non-FP arithmetic. This is why the whole-region
lowering matters.

## Competitiveness, actual measured full process

CPU0, 19 shuffled paired blocks, 798 measured +42 warm, identical
checksum line, same algorithm, same allocation representation and
original init/checksum code across Sylor arms. Optimized C++ primary
GCC 14.2 -O3 -march=native -ffp-contract=off -fno-fast-math -std=c++20;
secondary scalar loop/SLP disabled. Whole process includes init/sweep/
checksum/print/startup; C++ uses vector default init, so separate kernel
campaign below. Focused baseline/AA, no whole compiler rebuilt.

| Case | off median ms | v1 ms | v2 ms | v4 ms | C++ ms | paired v4/off | paired v4/C++ |
|---|---:|---:|---:|---:|---:|---:|---:|
| 8x9x5 |1.50|1.58|1.56|1.52|3.94|1.023|.421|
| 3x1024x401 |10.02|2.64|2.41|2.97|5.27|.287|.454|
| 256x256x200 |196.59|54.03|12.05|8.44|9.75|.0415|.889|
| 263x257x257 |262.98|67.41|16.09|11.04|11.24|.0391|.954|
| 679x511x31 seeded |174.18|52.00|18.48|15.73|12.49|.0875|1.328|
| 2048x2048x8 seeded |629.76|256.52|174.70|161.13|92.93|.265|1.722|

Square/odd all 19 candidate wins over focused stock, paired ~24.1x,
25.6x; C++ comparisons are **ties/inconclusive** (intervals square
[.730,1.038], odd [.862,1.098]). Tiny startup dominated, paired
nonregression against off not established. Narrow C++ wall lead includes
process overhead, not proof of vector kernel superiority. Seeded/large
whole-process C++ retains meaningful lead.

## Kernel-only comparison with normal checked-in CLI

Separate instrumented-source campaign: same function, same output
checksum and measured in-process monotonic integer milliseconds after
init up to end of sweeps. 760 measured +40 warm, same CPU/19 paired
blocks. Ordinary pinned CLI built with --strict --cpu native
--no-zagd --no-foreground-cache, distinct from focused off/AA/v1/v2/v4.
C++ clocks bracket identical phase. All output checksums exact.
No clock added to actual per-cell loop.

| Case | CLI kernel median ms | focused off | v1 | v2 | v4 | C++ | paired v4/CLI |
|---|---:|---:|---:|---:|---:|---:|---:|
| narrow |12|11|2|2|2|2|.143|
| square |233|243|57|11|7|7|.0299|
| odd |290|295|76|14|8|7|.0274|
| seeded |174|187|47|9|7|5|.0357|
| large |578|590|164|72|61|55|.1038|

All 19 comparisons per case beat the ordinary stock CLI. Square ~33.5x
paired, odd ~36.5x, seeded 28x, large ~9.64x. Square and odd C++
kernel paired ratios 1.0 (integer clock), large 1.111 [.929,1.283],
seeded 1.25 [.778,1.60]; no generally established faster-than-C++
kernel. Large paired whole process v4/C++ 1.714 [1.364,1.916].
Wall minus measured sweep (median per process, includes allocation,
init, checksum, other output, startup/free; not attribution of individual
phases) for large is ~110.3ms v4 vs45.6ms C++, so the remaining whole
process discrepancy is mostly outside the sweep. This motivates
separate phase investigation and transfer of the verified stream
representation to actual other single-window/initialization or
checksum sources, rather than another stencil instruction tweak.
No production/default promotion: tiny floor inconclusive, unknown
owner/fenv/target modes not admitted; AVX width choice and full
Performance→Efficiency policy still require proof and protected
measurements. No claim to beat optimized C++ broadly.
