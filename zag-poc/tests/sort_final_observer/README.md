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
