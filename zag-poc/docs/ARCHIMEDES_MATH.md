# What the optimizer can prove

Consider the [scalar dependency chain](../benchmarks/cases/loop_chain.syl).
Each of its 50,000,000 iterations multiplies an integer by 33, adds 17
and keeps its low 24 bits. The starting state is 1,234,567. Each of the
following builds must print `14333703` and exit successfully.

```sh
file=benchmarks/cases/loop_chain.syl
./archimedes "$file" --archimedes-report --archimedes-recurrence=plain -o plain
./archimedes "$file" --archimedes-report -o encoded
./archimedes "$file" --archimedes-report --archimedes-math=on -o composed
./plain && ./encoded && ./composed
```

## Keep the work, change the register representation

Suppose the update is `F(x) = ((1 + 2^s)x + c) mod 2^k`. Here
`s = 5`, `c = 17` and `k = 24`. We want a representation in which one
instruction handles both the increment and the reduction in precision.

Set `B = c × 2^(64−k−s)`. Keep the following value in a 64-bit register.

```text
E(x) = x × 2^(64−k) + B     (mod 2^64)
```

Multiplication by `1 + 2^s` contributes an extra `2^s × B`, exactly
`c × 2^(64−k)`. The subtraction implicit in reducing modulo `2^k`
disappears, since every discarded multiple becomes a multiple of
`2^64`. This proves the identity

```text
E(F(x)) = E(x) + (E(x) << s)     (mod 2^64)
```

The right side fits one shifted-register AArch64 ADD. The counter and
branch still execute once per iteration. On exit, subtract the bias
modulo `2^64`, shift right logically by `64−k`, and restore the result
width. For zero trips the original unreduced input must survive.

The emitter rechecks the actual lowered instructions. The mask must be a
contiguous low mask, the increment invariant and the state private. The
width must fit the original binding and `k + s ≤ 64`. A read in a callback
or an extra write would invalidate the representation. The compiler
leaves declined loops available to the ordinary backend.

## Allow a different algorithm

When the developer selects `--archimedes-math=on`, a separate pass can
compose a verified affine update. For `F(x) = ax+b`, the composition
`(a,b) ∘ (u,v)` has coefficients `(au, av+b)`. The identity is
`(1,0)`. Binary powering builds the requested number of updates with
logarithmically many compositions. All arithmetic is projected onto
the retained low bits. This projection commutes with addition and
multiplication. A mask with a gap could erase a carry required on a
later step, so it cannot use the same proof.

Entry guards preserve the empty range. Short runs keep the ordinary
loop. The current minimum for the composed path is 64 trips. Width,
endpoint and effect checks are part of the proof. The two kinds of build
belong in separate benchmark categories.

## Reproduce

```sh
bash tests/run_sylor_2027.sh aloop aloop_bias aloop_math areduce adot
```

The gates compare fresh inputs with independent arithmetic, examine the
generated loops and exercise rejected patterns. A separate
[ordered floating-point reduction](ADOT.md) keeps each multiply and add
in source order. Integer ring identities do not justify reassociation
of binary floating-point operations. The [ordered map pass](AMAP.md) uses
multiple lanes across independent elements and preserves the order of
operations within each element.

For a higher-level example, see [nearest targets](NEAREST.md). It
compares exact squared distances with deterministic tie handling.
Applications can change the tie rule without changing the underlying
distance calculation.

These are restricted identities. A proof of equality says nothing
about how long an implementation takes on a particular device. Use
the [paired measurements](ARCHIMEDES_STUDY.md) to test that question.

## Reduce an exact decimal loop with a count read at launch

The [metered charge example](../examples/script27/exact_runtime_series.syls)
takes a signed count on its command line. Try the opt-in path on Apple
Silicon from a Sylor 2027 project.

```sh
./archimedes examples/script27/exact_runtime_series.syls --archimedes-math=on --archimedes-report -o charge
./charge 160000000
```

The result is `16000000.25`. A report line beginning with
`Archimedes exact_decimal_series_guarded=` means the compiler emitted
both a checked shortcut and the ordered exact loop.

Write the scaled balance as `s`, its invariant signed change as `d`
and the runtime count as `n`. The compiler evaluates the inputs once.
The only work in the original range is that update. If `n <= 0`,
the body never executes. Otherwise the shortcut needs both operands
in the small representation, whose coefficient limits are
`L = −2⁶²` and `H = 2⁶² − 1`. For a zero change it keeps the balance.
For a nonzero change it checks the following bound before multiplying.

```text
d > 0      n ≤ floor((H − s) / d)
d < 0      n ≤ floor((s − L) / (−d))
```

The largest possible distance is H − L = 2⁶³ − 1. Thus the distance
calculation, magnitude and signed product fit in 64 bits. Every prefix
of this monotone sequence lies between the checked endpoints. No
intermediate could require wider storage. If any condition fails,
the ordinary exact loop still runs, including its allocation, release
and digit-budget checks.

### Measurement on Apple M5

The [fixture](../tests/exact_runtime_series/command.syls) prints a marker
when reading its count. Each process printed the marker once and the
expected exact amount. The same integrated compiler (`8ea04f2897bf3509`)
built both variants. The ordered executable matched the previous
compiler's output byte for byte. For each input one warmup per side
preceded seven alternating timed pairs. Times include process startup
and captured output. They exclude compilation.

| Signed count | Median ordered | Median guarded |
| ---: | ---: | ---: |
| −17 | 1.322 ms | 1.351 ms |
| 0 | 1.279 ms | 1.269 ms |
| 31 | 1.280 ms | 1.276 ms |
| 1,000,001 | 11.945 ms | 1.251 ms |
| 160,000,000 | 1,703.774 ms | 1.914 ms |

These [raw measurements](../benchmarks/apple-silicon-2027/exact-runtime-series.tsv)
compare two Sylor policies on one machine. At small counts launch
overhead dominates. Run `ZNC="$PWD/archimedes" bash tests/run_exact_runtime_series.sh`
for signed limits, wide arithmetic, rejected shortcuts and checked execution.

## Exact range totals

`sum(range(start, stop, step))` in compact Script computes a signed
64-bit result directly on the three native targets. It evaluates each
argument once in source order. A zero step is an error. An empty range
with a valid step sums to zero. A nonempty range has

```
intervals = floor((distance - 1) / abs(step))
count = intervals + 1
last = start + intervals * step
total = count * (start + last) / 2
```

The compiler-owned helper maps signed endpoints into unsigned order by
toggling bit 63. Its distance and span fit one unsigned word, even for a
range crossing zero. A singleton returns immediately. For two or more
terms, the distinct signed endpoints have a combined magnitude below
2^64. If count is odd then the two endpoints have the same parity, so
their sum is even. Divide the even factor before multiplication, then
compare to a quotient of the signed limit to check the product. This
avoids rounding and intermediate signed overflow.

A loop with a fresh `i64` accumulator and just `total += i` over
`range(n)` can take the related guarded path with
`--archimedes-math=on`. Its initial value need not be zero. For positive
`n` up to 2^32, half the even factor times the other factor fits a signed
word. Every increment is nonnegative. The final sum fitting proves that
each update fits. The compiler emits the ordinary loop as a fallback for
unproven cases, retaining its original behavior and a single evaluation
of the bound. Run `tests/run_archimedes_range_sum.sh` for the dynamic
boundary, overflow, shadowing and side-effect cases.

### Literal ranges with signed steps

With the same math option a fresh literal `i64` accumulator and literal
bounds can also use a nonzero start, a negative stride or an interval
that crosses zero. A successful proof removes the loop and emits its
constant result. The compiler reports `constant-i64-range-sum`.

```sylor
total: i64 = -17
for tick in range(-4000000000, 4000000001):
    total += tick
print(total)
```

The answer is `-17`. Checking only that answer would be unsound. For
example, changing the endpoints to `-4300000000` and `4300000001`
leaves the mathematical answer unchanged but overflows on the way.

The smallest and largest partial sums of an arithmetic progression occur
at its initial value, its end or where its terms change sign. Split a
crossing progression just before its first nonnegative or nonpositive
term, depending on direction. Each piece then has monotone partial sums.
Use the distance formula above to obtain the last included point, divide
an even factor before multiplying, and check the product and its addition
to the preceding endpoint. Empty ranges preserve the initial value.

This proof accepts decimal literals of at most 18 digits plus optional
unary minus. Differences, pair sums, and the span to the last term then
fit signed 64 bits. A product whose magnitude exceeds the positive signed
limit declines the proof, even if adding an opposite-sign seed could
bring it back into range. Calls, extra statements, nonlocal writes and
operator overrides retain their original behavior. The dynamic zero-based
guard remains available independently.

Run `tests/run_archimedes_constant_range.sh` for a differential check on
23,534 small ranges, checked and default builds at both signed limits,
rejected intermediate overflows and a portable package replay.

When the seed comes from runtime input, the compiler uses the same prefix
proof to compute an admissible seed interval. If `p` is the smallest
prefix sum and `q` is the largest, it uses the inclusive interval
`[INT64_MIN - p, INT64_MAX - q]`. Both extrema include the zero prefix.
The fast path reads the initialized local once and adds the final offset
when the seed is in that interval. A seed outside the interval enters the
original loop with its original value. Initializers, including calls,
execute before either path.

For example, the ascending range above has a total offset of zero but a
negative prefix of `-8000000002000000000`. It can skip the loop for seeds
from `-1223372034854775808` through `9223372036854775807`. The shortcut
uses one signed comparison in this case. Ranges with eight trips or fewer
and a runtime seed keep their ordinary loop. The report witness
`seed-guarded-i64-range-sum` identifies the emitted guard. Use
`tests/run_archimedes_range_seed.sh` for default and checked execution
and strict-module object output on the supported native targets.

### Variable sampling intervals

The [window example](../examples/script27/range_windows.syls) changes both
the start and the step. Build it with an edition-2027 manifest and the
default settings on Apple Silicon. Supply 128 or 10000000 as the first
argument. Both variants use the range formula. The later one uses native
unsigned division and comparison directly, removing the software emulation
previously needed for values above the signed range.

| Windows | Result | Earlier median | Candidate median | Earlier instructions | Candidate instructions |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 128 | 175089387 | <0.01 s | <0.01 s | 10,238,064 | 10,204,258 |
| 10,000,000 | 13678476723635 | 0.34 s | 0.27 s | 6,996,053,009 | 5,407,762,154 |

The [nine alternating pairs per input](../benchmarks/apple-silicon-2027/range-windows.tsv)
are from one M5. Digests identify the baseline as `5feba6e312e640ea`
and the isolated candidate as `3057ef018e2dfd96`. Text shrank from
9,424 to 8,704 bytes. Measurements include process launch and output,
exclude compilation, and could overlap other work. The small case was
below the timing resolution. All 36 results matched.
