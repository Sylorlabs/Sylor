# Native register-first integer leaf experiment

The crossed caller/helper test pointed to the arithmetic body rather than
further argument marshaling. This branch admits an unannotated, private,
non-generic, noncapturing function consisting of one returned expression
over 1–6 ordinary i64 parameters. It declines the checked/sanitized and
edition-2027 paths. Operators are ordinary word add, subtract, multiply and
AND, with a known i64 left spine for every binary node. No calls, pointer
operations, observable reads/writes, or ambiguous narrowing are admitted.

The plan uses RAX, R10 and R11, disjoint from the untouched argument
registers. At a given depth the left value occupies its own register;
the right subtree starts one register deeper. The depth and node budgets
refuse a plan that doesn't fit; rejection publishes no instructions or
labels. A register-immediate operation is used only within the x86
signed-imm32 range. With no memory, call, or callee-saved register live,
the frame can be omitted. This proof obligation concerns the existing
i64 word semantics, not a new claim about signed overflow in checked modes.

To reproduce, build the focused `selfhost/native/peephole_source_probe.zag`
with the same checked-in #84 seed from 18d9083/b0a3fd1 and this checkout.
Use `--no-analyze --no-zagd --no-foreground-cache`. Then run the two
benchmark scripts and the oracle script with the baseline and candidate
driver and distinct fresh directories. Retained-call GCC controls use
`noinline,noclone`; freely optimized GCC can still inline. Native code
comes from the unchanged workload sources, but the driver is not a rebuilt
ordinary compiler CLI.

## Results

The candidate matched an independent word-arithmetic oracle on 357
boundary/random results, including signed extrema and masks above imm32.
A fallback-only program covering narrower types, literal-left expressions,
register pressure, division and side effects produced a byte-identical
ELF. The existing audio_render, strings and struct_basic examples also
remained byte identical and executed successfully. The mixed call fixture
and its updated fallback-only program passed both compiler configurations.

| Same source and algorithm | Baseline Zag | Register-first Zag | GCC -O3 | GCC -O3, call retained |
| --- | ---: | ---: | ---: | ---: |
| Integer kernel, 10 M calls | 51.24 ms | 27.12 ms | 16.41 ms | 19.63 ms |
| Stacked 8-bit RGB, 250k pixels × 12 stages | 30.75 ms | 18.22 ms | 7.26 ms | 13.78 ms |

Native x86-64, pinned CPU1, shuffled whole-process rounds across three
runtime seeds: 15 rounds for the integer kernel, 13 for RGB. All 112
timed checksums matched independent oracles. RGB is a synthetic fixed-
precision color-effects holdout, not a ZagKit renderer or GPU benchmark.
The integer helper's static machine code fell from 71 instructions to 28,
with zero frame or explicit stack operands in the new body. The old
static count includes cold epilogue code; it is not an executed count.
The smaller gap versus retained-call GCC is informative, but the
freely optimized C++ baseline remains the competitive bar.
