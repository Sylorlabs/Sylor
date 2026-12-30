# Decimal arithmetic and floating-point output

## Pick a representation

The following edition-2027 Script runs on Apple Silicon macOS and both
Linux targets, ARM64 and x86-64. Its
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

On all three targets, edition 2027 uses exact decimal addition and subtraction
for closed inferred expressions in compact Script and ordinary Sylor.
Decimal and scientific notation are read from the source digits. Integer
literals in the same expression share its decimal scale.

- Literal-only expressions can be evaluated during compilation. For a
  straight-line sequence, exact local bindings propagate while the compiler
  can prove their values.
- Inferred locals can remain exact through assignments, lexical scopes,
  branches, and loops. Comparisons produce booleans. Printing an inferred
  decimal displays its exact value, with a fractional digit for whole results.
- An explicitly typed `f32` or `f64` slot, parameter, return, or cast can
  observe a copy. A closed expression formed from an inferred decimal rounds
  once at that boundary, to nearest with ties to even. The original local
  remains exact. A formula written directly with literals in an explicitly
  typed binary slot uses IEEE operations at the declared precision.

```syl
fn main() i32 {
    let balance = 1e-1 + 0.2;
    let observed: f64 = balance;
    let binary: f64 = 0.1 + 0.2;
    _zag_println(balance == 0.3);   // 1
    _zag_println(observed == 0.3);  // 1
    _zag_println(observed);         // 0.3
    _zag_println(binary);           // 0.30000000000000004
    return 0;
}
```

The native control-flow path uses a uniform decimal scale for its selected locals. When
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
storage or a coefficient beyond the selected digit budget. An operation
that may allocate also produces a compile-time E2705 under `@noalloc` or
`@realtime`.
Decimal printing still uses allocating storage even with proven arithmetic.
The independent front-end restrictions on real-time loops remain in effect.
On Apple Silicon macOS, Linux ARM64, and Linux x86-64, use
`--archimedes-report` to find `exact_decimal_i64` functions. Run
`bash tests/run_archimedes_decimal_bounds.sh` to check the proof and fallback.

### Exact storage budget

Native edition-2027 compilation defaults to 4,096 digits. Pass
`--inferred-decimal-digits=16384` to allow up to 16,384 digits in literal
folding and dynamic exact arithmetic. For example, this program prints
`1` at the larger budget.

```syl
fn main() i32 {
    let amount = 1e5000 + 1.0;
    _zag_println(amount > 1e5000);
    return 0;
}
```

```sh
./archimedes large.syl -o large --inferred-decimal-digits=16384
./large
```

The budget bounds source digits and the coefficients after scale alignment.
An operation that needs more digits reports E2705 instead of losing digits.
The larger budget still requires an allocation-permitting context for
operations that may need storage. Explicit `--inferred-decimal-digits=4096`
selects the same policy as omission. The flag applies to native exact
arithmetic. The checked `std:decimal` API keeps its existing explicit limits.

### When the compiler cannot keep a value exact

The compiler reports **E2706** when an inferred local is part of supported
additive arithmetic but its uses prevent an exact representation. Examples
include taking an accumulator's address, retaining it in an aggregate, and
capturing it in a closure. A plain inferred literal used through an ordinary
pointer can follow the existing binary ABI when it has no such additive use.

For checked storage, exact operations outside this scope, or caller-chosen
capacity, use [`std:decimal`](../std/decimal.syl). If you want binary
arithmetic for a value, give the original declaration an `f32` or `f64`
type. For a project-wide build override on these targets, pass
`--inferred-decimal=binary`. The default is `--inferred-decimal=exact`.
This setting is independent of the Archimedes optimization level.

The inferred representation covers base-10 addition, subtraction,
negation and comparison over closed groups. It uses a shared scale per
lowered function. Widely different magnitudes can exhaust its digit budget.
Choose a checked decimal operation when you need an explicit storage or
overflow policy. These native control-flow and IEEE conversion guarantees
apply to macOS ARM64, Linux ARM64 and Linux x86-64 builds of edition 2027.

## Printing typed binary values

The ARM64 and Linux x86-64 edition-2027 backends share an integer
renderer with a 3,200-byte stack workspace to choose a shortest decimal spelling. It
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

Run `bash tests/run_inferred_decimal.sh` on Apple Silicon with the native
compiler. It exercises compact and expanded Script, scoped
locals, explicit comparisons, pointer and function-call refusals, and the
binary override. The gate uses fixed binary32 and binary64 bit patterns derived from exact
rational rounding. They cover ties, subnormals, signed underflow and
overflow. It checks the emitted executables in ordinary, checked, and
memory-sanitized builds. Run `bash tests/run_decimal_digits.sh` for the
opt-in budget, storage limits, and cache isolation.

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
