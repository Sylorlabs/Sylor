# Streaming dot products and ordered sums on Apple Silicon

The macOS arm64 native backend recognizes these edition 2027 loops under
balanced or performance mode. The existing integer sum pass has priority.
No math shortcut, source annotation, runtime helper or extra flag is needed.

A typed slice correlation needs only ordinary Sylor:

```syl
fn correlate(samples: @borrows []f32, template: @borrows []f32) f64 {
    let i: i64 = 0;
    let score: f64 = 0.0;
    while (i < samples.len) {
        score = score + (samples[i] as f64) * (template[i] as f64);
        i = i + 1;
    }
    return score;
}
```

The [complete example](../examples/slice_correlation.syl) allocates and
fills two sample blocks, runs the kernel, prints its checksum, and frees
both blocks. Its default nine-element correlation prints `-375`.

The [integer sample correlation](../examples/integer_slice_correlation.syl)
uses ordinary signed slices and prints `-8388607875` for its default
nine-element input.

```syl
fn correlate(samples: @borrows []i32, coefficients: @borrows []i32) i64 {
    let i: i64 = 0;
    let score: i64 = 0;
    while (i < samples.len) {
        score = score + (samples[i] as i64) * (coefficients[i] as i64);
        i = i + 1;
    }
    return score;
}
```

| Inputs | Accumulator | Main loop | Instructions per pass |
| --- | --- | --- | ---: |
| Two `*i32` | i32 | Four pairs with NEON MUL and ADD | 6 |
| Two `*i32`, each cast to i64 | i64 | Four pairs with signed SMLAL and SMLAL2 | 6 |
| Two `[]i32`, each cast to i64 | i64 | Four pairs with signed SMLAL and SMLAL2 and block range tracking | 10 |
| Two `*i64` | i64 | One pair with scalar MADD | 5 |
| Two `*f32` or two `[]f32` | f32 | One pair with FMUL and FADD | 10 |
| Two `*f64` or two `[]f64` | f64 | One pair with FMUL and FADD | 6 |
| Two binary32 streams, each cast to f64 | f64 | One widened pair with FMUL and FADD | 8 |
| One floating stream in those same precisions | f32 or f64 | One element with FADD | 6, 4 or 5 respectively |

Each count includes loads, arithmetic, counter and branch. The raw NEON
cases use five-instruction scalar tails. The integer slice tail uses the
same exact ordered retry as a block outside the range envelope.
Setup and final stores are outside
these counts. The loop uses only caller-saved registers with no calls,
spills, heap allocation or generated data tables. The input pointers
remain unchanged.

## Proof domain

The existing loop gate requires an uncapped, strict comparison with two
statements, no enclosing loop and a private frame. The pre-loop instruction
scan rejects materialization of the frame address and prefixes over 1,024
operations. The expression matcher resolves local slots through the native
frame environment and checks the exact stream types, scalar layouts and byte
strides. Slice streams can use inline local descriptors or
by-value slice parameters. The private index is signed i32 or i64.
The bound is a distinct stable signed local no wider than the index or a
nonnegative integer literal that fits. With an i64 index, a slice
loop can use `.len` of an accessed stream directly. Only a distinct accumulator updated
on the left of addition and an exact unit step are accepted. Each read
uses the unmodified index. A cast around a product cannot enable widening.

The fast-call and compact-layout policies must be active. Other targets,
legacy layout, off, checked, memory sanitizer, debug and hot builds keep
the ordinary path for these loops. Mixed slice and raw streams, pending
slice cleanups, mismatched widths, changed bounds, shifted indices, calls, address
exposure and extra assignments also fall back. Checked accesses must
retain the original per-element diagnostics. This optimization assumes
ordinary valid, stable, readable memory for each executed element.
Racing writes, device I/O, forged pointers into private frame slots and
invalid raw buffers are outside this proof.

### Control and reads

The entry comparison is signed. On an empty or reversed interval execution
branches around both streams and the accumulator before loading them or
storing any local. Otherwise define N = bound − start. Strict comparison
and a representable bound ensure every increment through the final bound
fits. Even when start is negative, 1 ≤ N ≤ 2⁶⁴ − 1. A 64-bit subtraction
therefore gives the exact unsigned counter. The initial byte address is
base + start × stride under ordinary machine address arithmetic. Advancing
one element per read gives base + (start + j) × stride at iteration j.

For a nonempty slice reduction, the entry guards also prove
`0 <= start` and `bound <= length` for every stream. This keeps each
executed subscript within its descriptor's length. Ordered floating loops read one
element per stream per iteration. Integer slice dots process fewer than
four pairs in an ordered scalar block without SIMD setup.
A failed bounds proof enters the original loop before reading the
seed or an element, retaining the first failing access and its
preceding operations.

For the four-lane loops, logical shift and masking give N = 4q + r,
0 ≤ r < 4. The two 16-byte loads for each group cover exactly indices
4j through 4j + 3 relative to start. The two signed scalar loads per tail
step cover the final r pairs. With q = 0 the original counter is already r.
The ordered floating and i64 cases process one index at a time. Coincident or
partially overlapping inputs are safe because neither stream is written.
The only visible writes are the final accumulator and index set to bound.

### Integer precision

The existing raw-pointer path matches the current ordinary backend's
unchecked signed accumulation, which stores the low w bits, w = 32
or 64. Projection modulo 2ʷ commutes with addition and multiplication,
so each lane may sum a disjoint subsequence. The final scalar sum adds
the initial accumulator exactly once. For i32 results every low product
and lane sum suffices. For i64 results from i32 inputs the two widening
instructions sign-extend both halves independently. Every signed 32-by-32
product fits i64. The merged lanes and scalar MADD therefore agree even
if the sum wraps or if the product does not fit i32. Signed tail loads
extend to 64 bits before MADD. For raw i64 inputs MADD directly yields
the required low 64 bits. No integer term is skipped.

The integer slice path commits a vector block only when all its
source-order prefixes fit signed i64. A block has at most 1,024
pairs. Its initial score must satisfy `|score| <= 2^61` and each
operand must be in `[-2^26, 2^26)`. A signed 32-by-32 product is
exact in i64. The sum of its block's product magnitudes is at most
`1024 × (2^26)^2 = 2^62`. Every prefix including the initial
score fits, as do the lane sums and all the operations merging them.

For a signed i32 operand, adding the bias `2^26` modulo 2³² gives a
word below `2^27` exactly when the operand is in the allowed range.
The vector body ORs the biased operands in the block and checks those
high bits before committing. A failed operand check discards the
provisional lanes and rewinds just that block's stream cursors. An
initial score outside the envelope skips directly to the retry.

The retry widens and multiplies each pair in original order. It tests
whether each addition's result differs in sign from both operands.
A successful retry commits the result and continues at the next block.
On actual overflow, the compiler restores the ordinary frame from the
last proven score and index, then enters the original loop. This
preserves the current wrapping fallback and leaves any future
ordinary overflow diagnostics in source order. Bounds failures enter
ordinary lowering before any block runs.

### Floating precision

By default, arithmetic stays in source order, with the accumulator as the first
addition operand. Every product is rounded separately before addition
at the requested precision. There is no contraction, reassociation or
horizontal reduction. For binary32 the raw seed and elements keep the
normal binary32 to binary64 conversion and narrowing before single
precision arithmetic. Explicitly widened elements keep only promotion.
This retains the handling of signaling NaNs on input.

Under the ordinary Sylor floating environment on this target, a rounded
single-precision arithmetic result is representable exactly in double
precision. This includes signed zeros, subnormals and infinities. A NaN
result is quiet and its binary32 payload fits the widened significand
and survives narrowing. Consequently the intermediate transport of those
already rounded results through double precision and back is redundant.
Carrying the result in S0 preserves each subsequent input to FADD by
induction. Floating slice reductions enter the original loop whenever
FPCR is nonzero. The raw-pointer pass assumes the ordinary floating
environment described above.

### Exact widening on a 1/256 grid

Add `--archimedes-math=on --archimedes-report` to try the
`guarded-dyadic-f32-f64` reduction. This choice applies only to a
product of two slice elements explicitly widened from f32 to f64,
accumulated in f64. The option is off by default. The bounds guards and
FPCR check above run first. The fast path needs 64 through 1,048,576 pairs.

Let each accepted input be `a/256` with integer a in [−65,536, 65,535].
Let the initial score be +0 or a nonzero exact multiple of 2⁻¹⁶ with
magnitude at most 2³⁶. In units of 2⁻¹⁶ the bound is

```text
|seed| × 2¹⁶ + Σ |aᵢ bᵢ| ≤ 2⁵² + 2²⁰ × 2³² = 2⁵³
```

Every product, partial sum and original ordered prefix is exactly
representable as binary64. Every nonzero result is normal. Exact
cancellation under the required rounding mode gives +0. A +0 seed
cannot become −0 by adding zero products. A −0 seed stays on the
ordered path.

The generated code saves the thread's floating-point status and clears
it during the proof. Multiplication by 2¹⁶ and signed conversion check
the initial score. In each block, four-lane FCVTZS scales by 256 and
signals any inexact or invalid conversion. Signed saturation on shifting
the converted lanes left by 15 sets QC exactly outside the allowed
interval. Signed widening products run provisionally in parallel.
Only a clean cumulative status allows those lane sums into the score.
A rejected block rewinds both input cursors. The exact prefix is converted
back once and the original ordered instructions resume at the first
unaccepted pair. All paths restore the caller's status before any
ordered operation. No call, store to program data, or user callback
occurs during the probe.

The first check covers 64 pairs. Later blocks cover up to 1,024 pairs
at a time, leaving at most three scalars after the last full group.
This bounds the repeated reads on a failed proof. As with the other
slice algorithms, inputs must be ordinary stable memory. Code that
depends on observing transient thread status asynchronously must keep
this option off.

## Verification

From the compiler root, set ZNC to the patched compiler. BASE_ZNC, when
supplied, should be the same source snapshot built without the patch.
Both executables must be native Apple Silicon builds.

```sh
ZNC=/path/to/after bash tests/run_adot.sh
ZNC=/path/to/after BASE_ZNC=/path/to/before ADOT_TIMING=1 bash tests/run_adot.sh
ZNC=/path/to/after BASE_ZNC=/path/to/prior-slices ADOT_TIMING=1 bash tests/run_adot_slices.sh
ZNC=/path/to/after BASE_ZNC=/path/to/prior-integer-slices ADOT_TIMING=1 bash tests/run_adot_int_slices.sh
ZNC=/path/to/after bash tests/run_areduce.sh
```

The test harness runs compilation with an empty tool search path. It
checks the following independent properties.

* A Sylor reader checks complete loops in the generated Mach-O text against
  fixed instruction words including backward branch displacements. Nine
  kernels must contain eleven matching loops including tails. The new
  encoder test rejects ten malformed instructions.
* An interleaved scalar oracle compares integers and raw floating result
  bits for lengths 0 through 67 and sixteen input patterns, with negative
  starts, misalignment, identical streams and partially overlapping streams.
  Protected pages immediately follow the test buffers. Additional cases
  cover null empty loops, literal bounds, wraparound, final indices, NaNs,
  infinities, subnormals, signed zeros, cancellation and fused-rounding traps.
  Slice comparisons use the same inputs with descriptors ending at those
  pages, including identical and partially overlapping streams.
* Ten near misses must have zero promotions. With a baseline their binaries
  must match it byte for byte. Checked and sanitized builds must still exit
  with the allocator bounds diagnostic. Debug, hot and 2026 builds must
  contain none of the specialized loops. Performance and math-enabled shape
  binaries must match balanced.
* Each timing input uses two independently generated periodic sequences.
  A shell integer oracle sums one period and the tail, accounts for i32
  wrap and checks the printed result for every run. Every dyadic floating
  product scaled by eight is integral. Even the worst partial sum of those
  integers is bounded by 16,384 × 1,024 = 2²⁴ and is exactly representable.

The typed-slice gate decodes all six floating loops and their FPCR guards.
It checks empty and short lengths, failed source bounds, negative starts,
and local slice descriptors. A self-hosted Mach-O helper tests exact
result bits and FPSR under round-to-nearest, round-toward-positive and
flush-to-zero configurations. Its paired application timings cover
three-element repeated calls, repeated blocks of 16,381 elements, and
one streaming block of 1,048,576 elements. Each whole-process result
matches a periodic integer checksum.

The integer slice gate checks both guarded widening instructions,
ordered block retry, and positive and negative overflow after completed
blocks. It also checks protected page endpoints, empty results and final
indices. A deliberately forged descriptor tests that a failed later
bounds proof still reaches an earlier scalar fault. The timing compares
tiny and larger repeated calls, a streaming block, and early, middle and
late sample outliers.

## Measured example

One Apple M5, macOS arm64, balanced builds from the same native compiler
seed. The workload repeatedly scores two runtime-filled blocks of 16,381
samples for 3,072 passes, or 50,322,432 products. Each process includes
startup, allocation, initialization, all passes and publication. This is a
reused-block microbenchmark. Cache-cold streaming, tiny calls and full
applications may give different speedups.

The timing gate alternates order, changes the sample seed per pair, discards
one warm-up pair and reports separate medians over seven measured pairs.
Elapsed times come from Bash time including its launcher. Retired instructions
and peak resident bytes come from Darwin time -lp.

| Input → score | Before ms | After ms | Before M instructions | After M instructions |
| --- | ---: | ---: | ---: | ---: |
| i32 → i32 | 229 | 12 | 3944.5 | 89.1 |
| i64 → i64 | 218 | 22 | 3389.3 | 265.5 |
| i32 → i64 | 233 | 16 | 3897.4 | 89.6 |
| f32 → f32 | 687 | 43 | 4972.2 | 518.2 |
| f64 → f64 | 221 | 37 | 3993.7 | 317.0 |
| f32 → f64 | 227 | 38 | 4346.5 | 417.5 |

Across those six kernels the median peak resident sizes ranged from
1,605,632 to 1,720,320 bytes before and 1,589,248 to 1,703,936 after.
Building this one workload took 34 ms before and 30 ms after, with 504.6M
and 460.6M retired instructions and 9,322,496 and 9,256,960 resident bytes.
Its generated text shrank from 12,392 to 11,164 bytes. Reported data stayed
67,340 bytes. Signed file sizes were 49,664 and 33,152 bytes, affected by
page alignment. These measurements cover this fixture only.

The compiler itself grew from 11,512,588 to 11,537,148 text bytes (+0.21%)
and from 634,287 to 634,448 data bytes. Successive second and third native
bootstrap stages matched byte for byte.

Three additional paired builds of the compiler itself used the same
pre-existing native seed, alternating which source tree was built first.
The compiler invocation used `selfhost/native/znc.syl --target macos-arm64
--no-zagd --no-analyze --no-foreground-cache --archimedes-report` and
a fresh output that had to match the corresponding initial binary.
Elapsed medians were 12.35 and 12.41 seconds with overlapping ranges
of 11.16–12.47 and 11.92–12.86 seconds. Median retired instructions
rose from 195.99 to 196.51 billion and median peak resident size from
838,369,280 to 840,515,584 bytes. This small sample does not establish
a build-time improvement.

## Typed slice measurements

The tables below compare two Sylor builds on Apple M5. The earlier
compiler (`c87feee8041a90b8`) already optimized slice access. The
integrated compiler (`72d39c6d7c96c4bd`) added the ordered slice reduction
alongside other changes. Both used balanced mode on identical source.
Each cell gives the median of seven alternating pairs, in milliseconds.
The timer includes launch, allocation, initialization, computation, output
and release. Each output matched an independent integer oracle.

| Workload | f32 before / after | f64 before / after | f32 widened to f64 before / after |
| --- | ---: | ---: | ---: |
| 3 elements × 131,072 calls | 6 / 4 | 6 / 4 | 6 / 4 |
| 16,381 elements × 2,048 calls | 428 / 26 | 150 / 23 | 152 / 24 |
| 1,048,576 elements × 1 call | 23 / 11 | 15 / 11 | 15 / 11 |

Peak resident memory medians matched in all nine comparisons. In the
repeated 16,381-element f32 case, median retired instructions fell from
3.737 billion to 348 million. Reuse of the same inputs makes that case
distinct from the one-pass measurement. The shortest timings are close
to timer resolution.

The [integrated samples](../benchmarks/apple-silicon-2027/ordered-dot-integrated.tsv)
and [isolated samples](../benchmarks/apple-silicon-2027/ordered-dot.tsv)
include instructions and peak resident bytes. The isolated change
(`885e7e68848698d0` to `a83fe134c67216a6`) took the repeated f32 case
from 412 to 26 ms, with a 33,152-byte executable on each side. Use
`ADOT_TIMING=1` with the slice verification command above to repeat the study.

## Bounded integer reduction measurements

The following seven-pair M5 study compared the same widening i32
correlation program under balanced compilation. The earlier compiler
was `249c27104a2a4bf7`. The integrated build `af3397785a6a4f0f` also
includes Script and package-reader changes. All runs matched an
independent integer oracle. Both sides allocated, initialized and
released their buffers inside the timed process. Median peak resident
bytes matched on each row.

| Input | Earlier median | Integrated median | Retired instructions, millions |
| --- | ---: | ---: | ---: |
| 3 pairs repeated 131,072 times | 5 ms | 4 ms | 59 → 30 |
| 16,381 pairs repeated 2,048 times | 153 ms | 9 ms | 3,066 → 98 |
| 1,048,576 pairs once | 16 ms | 11 ms | 238 → 139 |
| Early outlier | 149 ms | 10 ms | 3,066 → 123 |
| Middle outlier | 157 ms | 10 ms | 3,066 → 123 |
| Late outlier | 155 ms | 10 ms | 3,066 → 123 |
| One outlier in every block | 149 ms | 23 ms | 3,066 → 500 |
| Every pair outside the vector bounds | 149 ms | 23 ms | 3,067 → 501 |

The five outlier cases use the repeated 16,381-pair input and retain
representable i64 partial sums. An earlier design replayed the entire
loop after a late outlier and raised the median from 152 to 156 ms in
its separate trial. Only the block-retry implementation is enabled.
The small-input timings include startup and have millisecond resolution.

See [integrated samples](../benchmarks/apple-silicon-2027/ordered-integer-dot-integrated.tsv)
and [isolated change](../benchmarks/apple-silicon-2027/ordered-integer-dot.tsv).
Set `ADOT_TIMING=1` with `BASE_ZNC` and `ZNC` when running
`tests/run_adot_int_slices.sh` to collect both wall time and instructions.

## Measured cost of the optional grid check

On one Apple M5, seven alternating pairs per input compared the same
balanced compiler (`4ddafea2fd32ceee`) with math off and on. The math-off
program matched the previous compiler's output byte for byte. Each
executable occupied 33,152 bytes. The 322 timed processes and 69 untimed
checks all matched the independent integer oracle. The harness includes
startup, allocation, filling and releasing both inputs, and printing the
checksum. Peak resident medians matched for all 23 inputs.

| Input | Math off | Math on | Median instructions in millions, off / on |
| --- | ---: | ---: | ---: |
| 3 pairs, 131,072 calls | 4 ms | 4 ms | 28.6 / 28.9 |
| 16,381 pairs, 2,048 calls | 24 ms | 9 ms | 281.8 / 98.1 |
| Same with a 1.25 seed | 24 ms | 9 ms | 281.8 / 98.1 |
| Same with a 2⁻¹⁸ seed | 24 ms | 24 ms | 281.8 / 281.8 |
| First input outside the bound | 24 ms | 24 ms | 281.7 / 282.1 |
| Middle input outside the bound | 24 ms | 18 ms | 281.8 / 206.0 |
| Last full group outside the bound | 24 ms | 10 ms | 281.7 / 113.7 |
| 1,048,576 pairs, one call | 13 ms | 12 ms | 196.9 / 191.0 |
| One call with an immediate rejection | 12 ms | 13 ms | 196.8 / 196.8 |

Every paired time improved for the repeated, qualifying 16,381-pair
cases. Single-pass results are sensitive to startup and measurement
noise. A failed check adds work, which is why this stays opt-in.
See the [input matrix](../benchmarks/apple-silicon-2027/dyadic-inputs.tsv)
and [raw timings](../benchmarks/apple-silicon-2027/dyadic-dot.tsv).

```sh
ZNC="$PWD/archimedes" bash tests/run_adot_dyadic.sh
ZNC="$PWD/archimedes" BASE_ZNC=/path/to/previous bash tests/run_adot_dyadic_bench.sh /path/to/new-results
```
