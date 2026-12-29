# Carry buffer ownership across merge passes

The pinned `programs/sort_bench.syl` merges each adjacent run to scratch,
then immediately copies it back to the original array. The experiment
extracts those actual function bodies as the Sylor baseline. Its alternate
whole-caller schedule merges one complete pass from the current owner into
the other buffer and exchanges their roles once. An unpaired final run
must still be copied to the new owner. The caller consumes the returned
owner, avoiding a final copy merely to recover a fixed pointer.

At pass entry the owner contains the same successive sorted runs as the
baseline. Each pair uses the original left-first comparison order and
drains its remaining items without further comparisons. Disjoint output
windows neither touch other pairs nor feed a later input during the pass.
By induction the next pass sees exactly the same runs and comparison count.
The comparison tally is an observable result in the baseline and is not
removed. The new schedule changes buffer identity and scratch contents:
it requires two disjoint initialized-as-needed private buffers, an
independent counter, no observation of intermediate writes or scratch,
and replacement of every live consumer of the original pointer's contents
before teardown. An alias, fixed destination contract or concurrently
observable write disqualifies this owner-returning version. It is not an
implementation of the existing public pointer behavior and is not a
compiler transform.

The verifier uses signed int32 inputs held in eight-byte slots, the same
layout in Sylor, optimized C17 and optimized C++20. For each of the six
plan/backend combinations, it compares every returned value and the
comparison counter against a separate Python run-pair oracle. Negative
values, duplicates, empty/tiny arrays, unpaired tails, ordered/reversed
inputs, and threshold-sized holdouts are covered. Store counts are logical
pass output stores, excluding the shared input/output harness and counter.
At 262,144 elements this removes 4,718,592 of 9,437,184 logical stores. For
two to four elements behavior remains exact; on some unpaired sizes the
last-run copy recovers less than half the stores. A logical store is not
a machine instruction, cache transaction, or measured speedup. No timing,
compiler default, or claim of beating equally transformed C/C++.

On Linux x86-64 run:
```sh
python3 -B verify.py /path/to/pinned/zag-poc "$(mktemp -d)"
```

### Sort-only timing, separate from the original correctness run

`python3 -B timing.py /path/to/pinned/zag-poc "$(mktemp -d)" 2`
generates exact-source timing variants. Both process inputs are copied and
scratch is touched before timing; clock timestamps use the Linux
`clock_gettime(CLOCK_MONOTONIC)` syscall in both. File I/O, allocation,
input copies, output normalization and verification are outside the measured
interval. GNU memory barriers fence C/C++ heap writes. This measures the
whole sort, including role dispatch, comparison tally and any copyback
(C/C++ may use the more efficient `memcpy` for its stock copyback).
No startup adjustment or clock overhead subtraction, particularly relevant
to the tiny case. These are process-per-sample warm-host measurements, not
isolated bare-metal results. The preset CPU is a logical CPU; CPU pinning
does not isolate neighbors or stop virtualization noise.

AMD EPYC 9V74 CPU 2, tested seed, GCC/G++ 14.2.0
`-O3 -march=native -flto`, two warmup and 19 randomized adjacent pairs per
case/language. All 570 recorded runs (and their warmups) matched the
independent full sorted buffer and comparison tally. The paired ratio
is median of per-round owner/stock, not the quotient of separate time
medians. The two-sided sign interval is exploratory (no multiple-fixture
adjustment or claim of independent bare-metal sampling).

On the 262,144-key LCG input Sylor owner won 17/19; paired median ratio
0.7413, sign interval [0.5966,0.8504]. Separate medians were 139.0→109.7 ms.
Optimized C++ using the owner schedule took 47.7 ms (separate median), so
Sylor was still 2.37x slower on the same schedule (median of same-round
ratios; pilot sign interval [1.96,2.94]). C and C++ had
inconclusive within-language effects on this large random case. The
original 1,000-key Sylor LCG fixture won 16/19; ordered and tiny Sylor bounds
included parity. There is no product/default claim. See the raw timing CSV
and result JSON for the remaining per-fixture results.

### Carrying both run heads: no-go as a default

`timing.py` with `--carry` compares the two owner-returning variants in
one executable per language. The unmodified owner route is also invoked
under a second label for same-route noise. Branch selection is at sort
entry; neither candidate changes the split tree or removes comparison
tally writes. Run `bash check_carry_guard.sh /path/to/pinned/zag-poc` for
7,224 additional exact Sylor comparisons with guarded pages abutting the
left or right end of the input and output windows, independently, over
all splits of lengths 0–41. Guard pages detect outer-window overruns, not
accesses crossing the internal split between the adjacent runs.

With private disjoint initialized windows, keep the first value in each
nonempty half. Compare them with the original left-first tie rule; reload
only the side that advanced, after checking its bound. After one half
ends, emit the cached remaining head once and drain the rest. An unpaired
run bypasses head seeding. Thus the candidate issues one logical source
load per element in the merged range. In the actual LCG1000 workload
this is 10,000 logical source reads instead of 27,454 in uncarried Sylor
source (10,000 elements emitted + 2 × 8,727 comparisons). These are
source-level counts, not cache misses or retired instructions.

The 855 recorded outputs matched the separate full-vector/count oracle.
CPU/flags and timing scope match the earlier pilot. On LCG262144, Sylor
carry/uncached was 0.9806 [0.8709, 1.0996], 10/19 wins; same-route noise
bound [0.8467, 1.0909]. There is no established speedup. The tiny nine-key
Sylor ratio was 1.0675 [1.0179, 1.2638] at nanosecond scale; it fails a
protected no-regression gate, with small-window noise caveats. Ordered
C++ also got slower in this run, 1.4511 [1.3042, 2.4845]. Do not infer
that fewer source reads guarantee faster code. No defaults or compiler
paths were changed. See the separate carry CSV/JSON for all fixtures.

Independent disassembly of the exact campaign verified that the Sylor
carry helper loads the source at its seeding and guarded advance points
but keeps both live heads in frame slots (`[rbp-0x58]`, `[rbp-0x60]`).
It reloads those slots at the compare and selected store. The two helper
extents are 2,806 bytes carry vs 1,607 bytes uncarried in this artifact.
The generated C/C++ carry keeps both heads in registers and its timed
machine code again matches across C17 and C++20. This isolates an actual
missed register-residency opportunity without assuming it is the entire
runtime difference. Do not treat one fewer algorithmic read as one fewer
hardware load, or target this isolated layout alone for promotion.

### Derive the diagnostic tally from the output cursor

Run `timing.py` with `--tally` for a matched same-image test on the
uncarried owner route. Before draining either tail, `k-lo` is exactly the
number of comparator steps: every step emits one result and advances k
once, without gaps. Update the tally once at that point, and do not touch
it if no comparison was done. No cached heads or additional loop state.
The actual LCG1000 case keeps 8,727 comparisons, but reduces tally
updates from 8,727 to 999. The protected scope requires the tally to be
private and disjoint from both buffers and no intermediate observation.
The Sylor native negative witness in `tally_alias_negative.syl` appends
to the two generated leaf definitions (everything in the tally run's
`run.syl` before `fn merge_return_owner`); the two-element aliased run
returns [1,2] before the rewrite and [1,1] after, as predicted. It must not
be admitted by a future compiler transform. The positive sort harness
uses disjoint allocations and a signed count starting at zero, bounded
well below overflow (also required by the matched C17/C++20 test).

The 855 recorded outputs matched the full vector/count oracle. Sylor
paired ratios: LCG1000 .9383 [0.7699,0.9649], odd65537 .8552
[0.6959,0.9697], large LCG .9468 [0.7944,1.0446], tiny9 1.0780
[1.0000,1.1975]. Same CPU, flags, and measurement scope as carry. Tiny does
not establish non-regression; larger ordered/LCG effects are uncertain.
No compiler defaults or threshold promotion. This tests tally motion,
not comparator skipping, independently of head carry.
