# Final merge emits only the caller's required observations

The exact pinned sort demo runs quicksort independently, sorts another
copy with bottom-up merge, and reports first/last five values, merge
comparison count, sortedness, and exact equality to the quicksort
result. It never exports its sorted buffer. The witness rewrites only
that closed call site: leave each earlier merge pass untouched, then
consume each final merge result immediately. Capture endpoints, check
adjacent values and compare every position with the independent
reference. Preserve left-wins ties, comparator count, final output
format/order, and original allocation/free bases. No hashing replaces
the observed full equality check.

At the unique last width (512 for the actual 1,000-item demo), the two
input runs are already initialized. In order, the stream is exactly
what the materialized final merge would write. Adjacent comparisons
therefore give exactly the stock sortedness predicate and traversing
the reference gives exactly stock equality. First and last five are
independent windows: for n=5..9 some values are correctly recorded
twice. Start the candidate only for n>=5 and within the signed size
bound; the stock demo is fixed at 1,000. Fixed-address output, pointer
escape, scratch observation, mutable/overlapping regions, interleaved
callbacks, or a caller that needs the full sorted result are outside
this closed candidate and must keep materialization.

Compare the prior pinned *copyback* final pass to the streaming final
pass: n writes to scratch plus n to the original array become ten
endpoint writes and two final report writes. At n=1000 that is
2,000 array writes replaced by 10 endpoint writes, plus the two flags.
The separate post-merge walks of the materialized sorted values are
not needed; the reference is still read for every value. An already
owner-returning baseline would instead write n, not 2n, for this pass.
Stores are analytical work counts, not a retired-store measurement.
The stream changes control flow; speed cannot be inferred from counts.

Run `python3 -B verify.py /path/to/pinned/zag-poc "$(mktemp -d)"`.
The original unmodified demo and source-derived candidate produced
byte-identical stdout and exact 8,727 comparisons. A runtime-input
extension preserves each caller's reports and exercises 152 additional
pairs: ordered, reversed, identical and signed duplicate-rich values,
odd/even powers and neighbors, overlapping endpoints, and first-party
reference mismatch injection. Python independently checks the first
and last values, exact merge comparison tally, and PASS/FAIL outcomes.
No timing, C/C++ competitiveness, native codegen change, or default
claim. This is a testable whole-caller contract candidate, not a
general compiler transformation.

A separate fault diagnostic bypasses whole-caller admission and feeds a
deliberately disordered final input run. Both the materialized oracle
and the streaming check report not sorted, while the streaming equality
still passes against the exact materialized output. This confirms the
sortedness observer is not merely asserted from the usual precondition.

## Matched timing: final merge plus report only

Run `python phase.py /path/to/pinned/zag-poc /path/to/new/scratch 2`.
This uses the pinned checked-in seed, not an experimental or self-hosted
compiler. The original 1,000-key demo is reproduced up to the last merge:
stable signed runs of 512 and 488 keys, with 999 final comparisons. The
timer does not cover earlier sort passes, quicksort, input loading or
printing. Both timed routes see the same prebuilt runs and independent
reference in eight-byte slots; both time all 13 report fields. The
materialized route writes one final buffer and scans it; there is no extra
copyback in this timing baseline. Inputs are canonical signed i32 values.
The C barrier preserves the materialized buffer, so this tests two
specified plans; it does not prove GCC cannot discover fusion unaided.
C17 and C++20 use GCC 14.2 -O3 -march=native -flto; their whole text is
not byte-identical. The optimized C++ streaming image uses scaled loads,
a register comparison count and register flag reductions.

Pinned AMD EPYC 9V74 CPU 2, real CLOCK_MONOTONIC syscall, 19 randomized
blocks plus two warmup blocks, with a same-route repeat in each block.
All 855 recorded and 90 warmup reports matched exactly, including
overlapping tiny endpoints and a mismatch in the asymmetric odd case.
The demo result was inconclusive: paired Sylor stream/materialized
0.895 [0.625,1.179], versus same-route 0.964 [0.699,1.645].
On 262,144 keys, stream/materialized was also inconclusive at
0.879 [0.736,1.045]. Same-plan C++ was 7.46x faster on the demo final
phase and 3.02x faster at 262,144 keys by paired medians. The tiny case
favored streaming, but it does not justify a default or a whole-sort
speedup claim. Raw timings and case-specific order-statistic intervals
are in phase.csv and phase.json. The wide same-route intervals are
part of the result, not evidence to tune thresholds.
