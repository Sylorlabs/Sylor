# IEEE decimal spelling oracle

Run the gate on Apple Silicon with a current native Sylor compiler.

```sh
ZNC=/path/to/archimedes bash tests/run_archimedes_text_oracle.sh
```

The gate compares all 25,344 lines of the existing binary32 and binary64
corpus with independently generated expected bytes. It builds the typed
formatter under off, balanced, checked, and memory-sanitized settings.
The test also alters individual lines to check rejection of a longer
round-trip spelling, a decimal tie rounded to an odd coefficient, a less
close shortest value, an overflow, and an alternate zero spelling.

The gate can emit the standalone Sylor program for inspection or reuse.

```sh
bash tests/run_archimedes_text_oracle.sh --emit-oracle >oracle.syl
```

The [standalone oracle](../tests/archimedes_text/oracle/main.syl) uses
edition 2026 and the measured formatter corpus uses edition 2027.

## Exact rounding interval

For a finite positive magnitude, let `m` be the integer significand,
including the implicit leading bit for normal values. Let `e` be
`max(1, stored_exponent) - bias - fraction_width`. The exact value is
`m × 2^e`. The oracle represents the center and its nearest-even rounding
bounds with the shared factor `2^(e-2)`. The center numerator is `4m`,
the upper numerator is `4m+2`, and the lower numerator is `4m-2`. At a
normal power of two above the minimum normal, the lower numerator is
`4m-1` because the preceding representable value has half the spacing.
Boundary midpoints belong to the interval exactly when `m` is even.

A negative binary shift is represented by multiplying each numerator by
a power of five and sharing a negative power of ten. A nonnegative
binary shift uses a power of two directly. All values then have exact
finite decimal expansions held as base-`10^9` integers. There is one
shared power per binary exponent, and projection onto a decimal grid
uses decimal limb selection and a test for any nonzero discarded digits.

The oracle searches decimal grids in increasing significant-digit count.
It chooses the closest grid point in the first nonempty interval and
selects the even decimal coefficient on an exact tie. It removes
insignificant zeros before rendering and applies the fixed and scientific
notation cutoffs at decimal exponents -4 and 16. The oracle implements
integer arithmetic and builds all output spellings directly from digits.
It never needs to parse a floating-point decimal.

The focused witnesses cover both IEEE widths, the first subnormal, the
first normal, maximum finite values, signed zero and infinity, even and
odd significand endpoints, and decimal ties in both rounding directions.
This gate checks spelling for the fixed corpus and focused witnesses.
