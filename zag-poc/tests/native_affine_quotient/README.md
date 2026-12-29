# Affine range exhaustion with at most one signed divide

`bash replay.sh /path/to/pinned/sylor/zag-poc /new/output-dir 2`.

Same pinned `std/range.syl` as the previous experiment. Four Sylor roles in
one strict native image: original replay, two-limb checked membership plus
terminal bisection, the same with a first-item bypass, and the same bypass
plus a closed-form terminal count. No production default changed.

The first-item shortcut comes after negative index, invalid cap/step, and
empty/wrong-direction checks; only then can cap zero return limit or return
the start item. It does not do arithmetic for a successor the caller never
asked for. Both bypass roles use exactly the same membership fast path for
nonzero indexes before exhaustion.

For the terminal path where an excluded 32-bit index is already proved,
N=ceil(D/M)≤excluded_index. Compute N=1+floor((D−1)/M). Subtract one with
borrow through the stored limbs, not signed subtraction of the raw word.
If M=2^63, inspect the high bit; a nonnegative word uses ordinary positive
signed division. Otherwise split D−1 as 2h+bit, where h fits signed i64.
Write h=qM+r; the extra quotient bit is
`r >= floor(M/2) + (M mod 2)*(1-bit)`.
The remainder product q*M is at most h. The preceding excluded-index proof
bounds 2q+correction+1 and the final signed i32 cast. No full-width signed overflow
or unsigned division lowering assumption is needed. This remains a proof
for the exact private pure range recurrence and demand, not permission to
skip side effects in some other iterator.

The held boundary cases distinguish cap from exhaustion at INT32_MAX and
the parity-sensitive final item at high-bit distances, including MIN step.
Python arbitrary precision is the independent contract. The separately
compiled C17/C++20 controls remain the previous same-bisection algorithm
(GCC 128-bit arithmetic); they are *not* same-division algorithm comparators.
CPU2 on AMD EPYC 9V74, warmed thread CPU including tuple consumption and
excluding process setup. Fast roles use longer batches to amortize timer
cost, paired by normalized CPU time per call.

| Query | stock µs | limb search µs | one-div + bypass µs | paired one-div/stock |
|---|---:|---:|---:|---:|
| First item | .0882 | .1523 | .0335 | .432 |
| Index 8 | .2358 | .2011 | .1936 | .733 |
| Index 8191 | 278.3 | .1473 | .1575 | .000528 |
| Exhausted long | 819.5 | .5261 | .1908 | .000243 |
| Item cap | 183.5 | .1186 | .1053 | .000571 |
| Exhausted shorter | 35.08 | .4841 | .1411 | .003896 |
| Odd unsigned-distance boundary | .1955 | .1958 | .1498 | .710 |

34,769 original test triples plus 50 explicit boundary triples. Two executed
native mutants were caught: rounding up every odd half-threshold and dropping
the high-bit quotient for MIN step. Across 1,008 warmed timing rows, each of
the seven one-div roles has the 19th of 24 ordered ratios below 1 versus stock.
Against the matched first-bypass search, one-div cuts terminal sample ratios
to .304 and .298. That isolates the terminal plan much better than comparing
across campaigns. C/C++ controls are intentionally not a parity scorecard
for this different terminal plan. This is still not an integrated release.
