# Indexed range queries without iterating over the earlier values

`bash replay.sh /path/to/pinned/sylor/zag-poc /new/output-dir 2`.
Strict native CLI builds an exact prefix of pinned `std/range.syl` with its
unchanged public item function, plus a separate candidate. No compiler, main
branch or standard-library default change.

For a nonempty directional range, let d be the positive mathematical distance
from start to stop; m is the positive step magnitude. Index j exists exactly
when m*j < d. The candidate checks once at min(requested, cap) and either
returns the item directly, reports limit, or searches for the first excluded
index in that bounded interval. The search uses at most 31 decisions and
never calls range_next_i64. It reports exhaustion before limit when they tie.
Invalid index remains prior to invalid step or cap; direction mismatch precedes
the item cap. The terminal index is the *first* excluded item, not the
requested index. A last representable item remains visible even when its
successor is outside signed 64 bit.

Distance and magnitude use nonnegative 32-bit limbs so the directional
distance can be 2^64−1 and |INT64_MIN| can be 2^63. With m.lo<=2^32−1 and
j<=2^31−1, the low limb product stays below 2^63; the high product plus its
carry is at most 2^62. Compare without dropping high bits. Reconstruct a
proven representable signed item using two base-2^32 limb additions or
subtractions and combine the resulting low 64 bits, not a potentially
overflowing signed multiply followed by addition.

Python uses unbounded arithmetic and ceiling division, not the same search.
Native C17/C++20 use the same search plan with GCC 128-bit arithmetic and an
opaque separate caller translation unit; neither claims the fastest possible
C algorithm. All three use warmed single-thread CPU time on AMD EPYC 9V74
CPU2; timing includes API result consumption, not process startup.
Stock replay excluded only for explicitly huge-index controls that could
require billions of genuine scalar calls; those still compare to Python
and both optimized native controls.

Results: 5,785 full-stock cases, seven giant-index cases on the candidate
and C/C++ only, 23,161 exact native result triples. Of 320 timed rows the
paired ratios of direct/stock were:

| Query | stock µs | direct µs | paired direct/stock |
|---|---:|---:|---:|
| First item | .095 | .223 | 2.405 |
| Index 8 | .279 | .169 | .543 |
| Index 8191 | 210.5 | .127 | .000593 |
| Exhaustion past the end | 896.4 | .598 | .000657 |
| Budget reached early | 135.5 | .114 | .000720 |

Fast roles use more timed repetitions to amortize clock overhead; compare
CPU per API call within each rotated block. Even with the direct algorithm,
C17 and C++20 led by ~29× and ~28× (paired) on index 8191. This is an
algorithmic gain versus replay, not a language win. First item regressed in
14/16 pairs, so no default. The next useful test is a compiler-owned
affine-transition certificate and a separate small-query path rather than
eliding work in cases where stock already takes one step.
