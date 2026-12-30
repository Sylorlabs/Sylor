# Signed constant division on Apple Silicon

Archimedes recognizes `i32` and `i64` dividends with a nonzero integer literal
divisor, including a unary negative literal, for both `/` and `%`. It uses
the existing Darwin optimization policy in balanced and performance modes.
The native entry point is [adivide.syl](../selfhost/native/adivide.syl).

The input expression still executes once, even for remainder by one. Variable
divisors, zero, unsupported operators or types, checked and memory-sanitized
builds, hot replacement, debug and off retain ordinary lowering. Zero thus
still reports `panic: division by zero` and exits 134. Unsigned words have
a separate lowering path and never enter this signed multiplier search.

## Full-width unsigned words in edition 2027

For `u64` and `usize` on Apple Silicon and Linux ARM64, Archimedes emits
UDIV and recovers the remainder with MSUB. It materializes ordered comparisons
using the unsigned condition codes LO, LS, HI and HS. On Linux x86-64 the
compiler clears the high dividend word before DIV, models the implicit register
uses and writes, and selects the unsigned comparison conditions. For any
nonzero divisor the quotient fits because the numerator is only one word.
In both backends the quotient times the divisor is at most the numerator.
The subtraction for the remainder therefore fits too.

[The word tests](../tests/run_unsigned_word.sh) compare both types against
bitwise long division using signed limbs. The 19-by-19 edge matrix and
4,096 generated pairs exercise values on both sides of the sign bit.
Additional cases cover literal-left expressions, operand effects, signed
controls, checked compilation, and zero divisors. Direct executables keep
the panic message and exit code 134. The Linux ARM64 object materializes
the 24 message bytes on a 16-byte-aligned stack on the error path, keeping
the scalar object free of private data references. The Linux x86-64
relocatable object uses the processor's divide exception.

On macOS the test links the exports as an object, a static archive, and a
dynamic library using Archimedes. The Linux ARM64 test uses a small Sylor
caller restricted to the known four-export fixture with zero relocations.
Linux x86-64 exercises the executable and builds the object.

## Rounding and overflow

Take the magnitude d of the divisor. Handle the most negative i64 divisor
separately as 2^63 so its magnitude never has to fit a signed i64.

* For d = 1 the quotient is the numerator, negated for a negative divisor.
  Native NEG wraps MIN / -1 to MIN. Remainder is zero in either case.
* For d = 2^k, k > 0, add d - 1 to negative numerators only. The result
  fits a signed word even for k = 63. Arithmetic right shift by k rounds
  down to the desired quotient. Subtract that quotient shifted left by k
  from the original word for remainder.
* Otherwise let W be the proved signed input width and let M = ceil(2^p / d).
  Choose p so the error e = M d - 2^p satisfies
  `0 < e <= 2^(p+1-W)`. For a positive magnitude a no larger than 2^(W-1),
  the overestimate in a M / 2^p is `a e / (d 2^p)`, at most 1/d and
  strictly less for a below the extra negative endpoint. The true quotient's
  fractional part is at most (d - 1)/d. Positive signed inputs therefore
  round down exactly. For any nonzero negative input the magnitude estimate
  lies strictly above floor(a/d) and at most one above it. Negating and
  rounding down gives exactly one less than truncation toward zero, even at
  equality. Adding the input's sign bit repairs this. Zero requires no repair.

The multiplication path obtains the quotient for positive d, then negates
it for a negative divisor if requested. The remainder uses MSUB to compute
`n - q*d` using the positive d and its quotient. Reversing both signs would
give the same product. Word arithmetic is sufficient because the signed
remainder is representable. Each i32 operation ends with its usual SXTW.

### Constructing the reciprocal without a wider host type

Write k = floor(log2 d). For a proved signed i32 and d below 2^31 choose
p = 32 + k. Then M fits unsigned 32 bits and n M fits a signed i64. One
ordinary MUL and an arithmetic shift suffice before the sign correction.
An i32 type annotation alone cannot justify this choice. Ordinary lowering
requires an actual SXTW on the value pushed by the input expression.
Other inputs use the full 64-bit calculation.

For i64 first try p = 63 + k. Begin with the quotient and remainder of
2^62 divided by d, then double k + 1 times. For each doubling use
`r >= d-r` for the carry test and `r - (d-r)` for the reduced large
remainder. Neither the residue nor the positive quotient overflows.
If `d-r <= 2^k`, q + 1 is a positive signed multiplier. Otherwise
`d-r > 2^k > d/2`, hence 2r < d. One more scale bit needs no division
and no additional carry test. The desired multiplier is exactly 2q + 1.
Its signed low word is `2*(q-2^62) + 1 - 2^63`, computed with representable
intermediates. SMULH obtains the signed high half. When M was represented
as M - 2^64, add n to that high half before the final arithmetic shift.
The planner uses at most 63 doublings and allocates no reciprocal table.

## Reuse and limits

For adjacent scalar assignments, the remainder path can reuse a quotient
in X0. This is limited to a positive non-power divisor and a direct local
slot. The entire preceding load and quotient sequence must match the newly
generated sequence, including the exact frame displacement and every
register and immediate. A single intervening scalar store must target a
distinct aligned slot. A different source, changed divisor, overwrite,
label or call prevents reuse. The replacement reloads n and emits MSUB.

The straight-line loop pass can also admit total constant divides. Its
existing eligibility, private-slot and width proofs still apply. Two scratch
registers are required. If pressure is too high the compiler declines loop
promotion. A spare invariant register can hoist a reciprocal or remainder
factor when the immediate is consumed by the next multiply. Otherwise the
constant stays in the loop. No loop iterations are removed.

The new scalar operations have explicit operands and preserve NZCV. They
sit outside the vector opcode range. The generic optimizer treats them as
opaque, which can limit unrelated folding. An isolated large literal can
need several MOVZ/MOVK instructions. Throughput gains depend on instruction
mix and reuse.

## Replay

From the compiler source directory, use native macOS arm64 executables.
The first runner needs ZNC. Supply the compiler built before the patch as
BASE_ZNC for paired runtime measurements. The optional self-build runner
uses two compilers built from the **same patched sources**. Build BASE_STAGE
with the older compiler and ZNC with BASE_STAGE. Both then compile the same
source and must generate byte-identical images on every run.

```sh
ZNC=/path/to/patched bash tests/run_adivide.sh
BASE_ZNC=/path/to/before ZNC=/path/to/patched ADIV_TIMING=1 ZAG_TEST_KEEP_WORK=1 bash tests/run_adivide.sh
BASE_STAGE=/path/to/first-stage ZNC=/path/to/second-stage bash tests/run_adivide_compiler.sh
```

The [matrix generator](../tests/divide/matrix.sh) creates 227 signed i64
and 141 signed i32 divisor cases. Two runtime seeds each drive 9,885 inputs
including signed endpoints, their neighborhoods and powers of two. Each
mode compares 14,550,720 results with dynamically evaluated SDIV and
remainder. The [native checker](../tests/divide/native.syl) reads only the
emitted Mach-O text. In the optimized matrix it found four SDIV instructions,
the four runtime references. The baseline had 740. The constant-only client
had none. Both hot-loop fixtures have an internal backedge with multiply
and remainder, no calls, no stack operations and no immediate loads.

The complete runner passed 27 behavior checks in each of off, balanced,
performance, checked, sanitized and pre-patch modes. These include side effects
in the numerator, variable and literal zero-divisor diagnostics, mixed-width
overflow, alias-sensitive quotient reuse and post-loop state. Hot and debug
shape checks also passed. The variable and unsigned client produced
byte-identical binaries before and after. Bootstrap stages two and three
were byte-identical.

## Measured results

Local Apple M5, Darwin arm64, core27 seed. Each program ran in a fresh
process with checked exit, stdout and stderr. After one warm-up pair, nine
measured pairs alternated order. Wall time includes process setup and the
Darwin measurement wrapper. Values are medians. The groups and packed rows
combine register promotion and constant arithmetic. The timestamps client
uses ordinary expression lowering and adjacent quotient reuse.

| Workload | Before ms | Balanced ms | Before retired | Balanced retired |
| --- | ---: | ---: | ---: | ---: |
| 31,597,074 signed i64 group positions | 97 | 26 | 1,844,131,269 | 516,194,335 |
| 21,843,842 mixed signed i32 updates | 245 | 90 | 2,415,909,534 | 733,260,845 |
| 26,843,543 signed timestamp splits | 96 | 83 | 1,864,382,633 | 1,621,915,854 |

The matrix text size changed from 120,944 to 106,532 bytes. The separate
compiler experiment used one warm-up pair and three measured pairs. Its
median changed from 10.239 s to 10.127 s and from 196,510,786,497 to
196,209,583,763 retired instructions. This small timing difference is
within observed run-to-run variation. It does not establish a general
compiler speedup.

## Unsigned constant division on Apple Silicon

Edition 2027 uses the same Darwin policy for `u64` and `usize`. For a
divisor of magnitude `2^k`, the quotient comprises bits `k..63` and the
remainder comprises bits `0..k-1`. Both use one non-wrapping 64-bit UBFM
instruction, including division by `2^63`. For divisor 1, the quotient is
the original value and the remainder is zero. The numerator always
executes once. A literal that decodes to zero uses the ordinary trap.
Signed inputs keep the signed path.

Other nonzero literals use UDIV with no redundant zero guard. Remainder
uses `n - q*d` via MSUB. For adjacent quotient and remainder operations,
reuse requires the exact former frame load, literal and UDIV followed
by a store to a distinct aligned scalar slot. The frame accesses must
encode without a scratch register. The remainder reloads the original
slot and reuses the quotient and divisor registers. Variable divisors,
different expressions, intervening effects and conflicting stores retain
ordinary lowering.

The first-party [unsigned word gate](../tests/run_unsigned_word.sh)
covers endpoint and effect-order cases, encoding refusals and the
original zero traps. The Darwin shape witness drops from six UDIVs to
one UDIV and four UBFM extracts in balanced and performance mode.

### Paired unsigned scan

The [append-only sensor log scan](../tests/unsigned_word/scan.syl.in)
accounts for 20 million records with varying payload lengths. Instantiate
its `DIVISOR` token with `4096`, `1000` or `block_size` in an edition-2027
project. Build identical source with each compiler and policy, then run
both executables with `/usr/bin/time -lp`. Compare checksums before timing.
Values below are medians of five alternating before/after pairs after a
warm-up on Apple M5. Wall time and retired instructions include process
startup. The [60 samples](../benchmarks/apple-silicon-2027/unsigned-division.tsv)
use compiler `07068dd20dd32fa3` as the baseline and `154cd9300e2b244d` as
the isolated candidate.

| Divisor | Mode | Before seconds | After seconds | Before retired | After retired |
| --- | --- | ---: | ---: | ---: | ---: |
| 4096 | Balanced | 0.09 | 0.07 | 1,710,477,252 | 1,410,467,283 |
| 1000 | Balanced | 0.09 | 0.07 | 1,710,519,061 | 1,430,481,372 |
| Runtime 1000 | Balanced | 0.09 | 0.09 | 1,750,490,295 | 1,750,546,164 |

Off produced identical binaries before and after for all three scans
and took 0.27 seconds each, with about 3.29 billion retired instructions.
The runtime-divisor balanced binary was also byte-identical. Balanced
text shrank from 924 to 800 bytes for 4096 and to 804 bytes for 1000.
