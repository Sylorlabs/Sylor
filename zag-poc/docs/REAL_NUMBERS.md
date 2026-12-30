# Decimal arithmetic and floating-point output

## Pick a representation

On Apple Silicon, the following compact Script uses the 2027 edition. Its
first comparison succeeds exactly. The second calculation requests binary
floating point and prints `0.30000000000000004`.

```syl
balance = 0.0
for point in range(3):
    balance += 0.1
if balance == 0.3:
    print("paid")

distance: float = 0.1
distance += 0.2
print(distance)
```

Try the [frost threshold example](../examples/script27/frost.syls) from the
compiler directory or from the unpacked Mac developer kit.

```sh
./archimedes examples/script27/frost.syls --no-zagd -o frost
./frost
```

There are currently two exact arithmetic paths for inferred values.

- Pure expressions composed of decimal literals, whole digits, negation,
  addition and subtraction can be calculated from the source digits during
  compilation. Each block carries its own facts. An intervening statement
  that could change a value stops that straight-line proof.
- The Apple Silicon backend can keep a group of mutable locals exact across
  branches and loops. It traces the uses of each inferred declaration at
  function scope. After removing candidates that escape the supported
  operations, it repeats the analysis until the remaining group is closed.
  Comparisons yield Boolean values and printing yields canonical text.

The second path uses a uniform decimal scale for the selected group. When
every intermediate coefficient provably fits a signed word, the compiler
uses ordinary `i64` addition, subtraction and comparison. For example, this
loop can run without allocating on Apple Silicon.

```syl
fn paid() bool @noalloc {
    let balance = 0.0;
    for (0..3) |i| { balance = balance + 0.1; }
    return balance == 0.3;
}
```

The proof tracks closed intervals of coefficients. It requires a counter
that advances by at least `s > 0` on every back edge. For a strict increasing
guard with initial gap at most `g > 0`, at most `floor((g-1)/s)` iterations
can precede a body entry. An inclusive guard uses `floor(g/s)`. Decreasing
guards reverse the gap. Each accumulator update must add or subtract an
invariant amount. The sum of the update intervals, each widened to include
zero for skipped branches, encloses one iteration's change. By induction,
adding that interval times the bound to the initial interval encloses every
body entry. One more walk checks each intermediate, keeping both old and new
values at each write. This includes early exits, zero trips and the last
guard. The proof checks its own arithmetic for overflow and excludes the
most negative signed value to make negation safe.

If the proof fails, the compiler represents a small signed coefficient
`c` as `2c`. A low bit of
one identifies an aligned, reference-counted decimal block. Addition and
subtraction promote to a larger block when a signed coefficient no longer
fits. Assignment replaces the previous value. A scope cleanup releases the
last owned value on every exit. The runtime reports E2705 on unavailable
storage or a coefficient beyond 4,096 digits. An operation that may allocate
also produces a compile-time E2705 under `@noalloc` or `@realtime`.
Decimal printing still uses allocating storage even with proven arithmetic.
The independent front-end restrictions on real-time loops remain in effect.
Use `--archimedes-report` to find `exact_decimal_i64` functions. Run
`bash tests/run_archimedes_decimal_bounds.sh` to check the proof and fallback.

**Current boundary.** This is a subset of the intended exact default.
Pointer use, calls with ordinary numeric parameters, capture, records,
some forms of control flow and escaping values can leave a group on the
ordinary binary path. The same applies to unsupported arithmetic and
other backends. The explicitly typed [decimal library](../std/decimal.syl)
offers checked operations and caller-selected capacity for programs that
need an exact result outside the inferred subset. Use `f32` or `f64` for
an explicit binary calculation.

## Printing typed binary values

The native 2027 ARM64 implementation uses integer arithmetic and a
3,200-byte stack workspace to choose a shortest decimal spelling. It
emits signed zero, infinity and NaN directly. For finite positive
`x = m × 2^e`, let `g` be one for an exact normal power of two above
the smallest normal and two otherwise. In units of `2^(e−2)` the
left midpoint, center and right midpoint are

```text
L = 4m − g       X = 4m       U = 4m + 2
```

A decimal in this interval rounds to the original value. Ties at the
endpoints belong to the original exactly when `m` is even. The smaller
left gap at a power of two accounts for the finer spacing of its
predecessor. At the smallest normal, the predecessor is subnormal and
the gap stays uniform.

The implementation multiplies the integers by powers of two or five
to obtain exact decimal digits with a common scale. It searches coarse
to fine for the first decimal grid with a coefficient in the interval.
It rounds the center to nearest with even ties, then clamps that result
to the admissible integer interval. No coarser grid could have worked.
Exponents from −4 through 15 use ordinary decimal notation. Larger and
smaller exponents use scientific notation. Formatting cannot recover a
source value that has already been rounded.

## Verification

Run `bash tests/run_archimedes_text.sh` in a source checkout. For each
of binary32 and binary64 it constructs 11 significands for every encoded
exponent, including zeros, subnormals and special values. The 25,344
spellings were independently checked by rational division. For each
precision from 1 through 17, divide both midpoints by the proposed decimal
step, round the lower endpoint up and the upper endpoint down, and exclude
odd-significand ties. The first nonempty integer interval gives the
minimum precision. The gate checks every output byte against the recorded
digest in off, balanced, checked and sanitized builds. It also tests
mixed exact and explicit inputs against human-readable answers.

These values exercise all exponents and selected boundaries. They do
not exhaust all binary32 or binary64 patterns.

## Checked access cost

Checked accesses previously examined up to 3,072 registry entries even
when only a few allocations had ever occurred. New allocations fill the
first empty entry or reuse a matching address. Release negates the address
to retain a tombstone. Neither operation can introduce a zero before an
occupied entry. A lookup may therefore stop at the first zero. It still
checks negative entries and handles a completely full table.

On a local M5, 16 alternating runs of the same 550-case rendering subset
used median instruction counts of 115,361,028,316 before and 338,673,151
after this change. Median wall times were 5.14 seconds and about 0.01
seconds. The latter is near the timer resolution. The full 25,344-line
output matched independently. These are checked runtime measurements
of this particular Sylor workload. They do not measure an advantage over
another language.
