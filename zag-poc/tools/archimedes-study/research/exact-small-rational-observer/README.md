# Bounded exact decimal-to-binary observer (research only)

The ordinary inferred decimal default remains exact. This witness explores
whether an **explicit binary observation** of a proven signed machine
coefficient can avoid allocating or materializing a decimal digit array.
It does not change any compiler default, decimal arithmetic or public contest.

The admitted domain is a signed 64-bit coefficient (including INT64_MIN),
a decimal scale from 0 through 18, and an IEEE binary32 or binary64 target.
The exact mathematical value is coefficient / 10^scale. For any nonzero
value in this domain the result is normal for both target formats. Generic
exact conversion remains necessary outside the admitted domain; this
witness refuses its unsupported input rather than approximating.

## Arithmetic argument

Normalize the positive rational by doubling the numerator until it reaches
the divisor, or doubling the divisor while it remains no larger than the
numerator. This produces d <= n < 2d and adjusts the binary exponent.
All normalized divisors are at most 2^63. After subtracting the implicit
leading bit, produce the remaining significand bits with quotient/remainder
steps; each doubled remainder is below 2^64. At the last bit, compare the
remainder r with d-r, rounding to nearest with ties to even. This avoids
overflow from doubling the final remainder, and a significand carry adjusts
the exponent. Sign and exponent are materialized once.

This is a bounded integer-rational conversion using familiar binary
long-division and rounding identities, not a claim of new mathematics or a
general arbitrary-precision algorithm.

## Reproduce

From this directory:

    bash run.sh /absolute/path/to/verified/native/archimedes

The model uses an independent arbitrary-precision rational quotient oracle,
103,156 directed/exhaustive/random cases and four scope refusal controls.
The executable consumes 836 real input records and compares each raw result
against that oracle. The second source uses **ordinary** inferred decimal
arithmetic with two runtime branch outcomes, then observes it in both f32
and f64. It compares raw IEEE bits and separately records allocator calls
around each conversion, not around file I/O and printing.

Verified Linux x86-64 on source ef15442c986f75a2e386dc699020aa700f2ee0a1
(after restoring bootstrap tooling at 0f7480ac8137ddca005add98040431152c1755b0);
native compiler SHA-256
93e912c887bd84fd8fe145a1c97e689443864c79fac2968d5a078b043d9595c6.
All 836 raw results matched. The four ordinary comparisons matched the
current generic exact converter; observed allocator call count per
conversion was 1 for existing generic conversion and 0 for the
experimental bounded observer. Both compiled with strict analysis.
The native refusal controls rejected scale 19 and unsupported precision.

No machine timing, public contest win, general exact-math throughput,
compiler integration, or native ARM evidence is claimed. Future integration
requires a verified bounded owner/range certificate, an explicit generic
fallback, IEEE subnormal/overflow and exact digit-budget holdouts, and
separate equivalent-method and fastest-method performance controls.
