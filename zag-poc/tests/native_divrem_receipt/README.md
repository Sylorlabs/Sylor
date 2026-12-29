# Reuse the remainder the CPU already computed
`bash replay.sh <pinned zag-poc> <new output directory> <CPU>` rebuilds
the strict, known range-cost probe and makes a fixed-size alternate ELF.
This is a witness for a lowering, not a general binary rewriter or a
change to the ordinary compiler.

The high-bit excluded-range path computes nonnegative half-distance divided
by a strictly positive signed divisor. The original saves the quotient,
reloads both inputs and recomputes `half - quotient * divisor`. On x86-64
the same IDIV already produces the exact remainder in RDX. The receipt
stores RDX in the existing remainder slot and skips the reload/push/pop,
multiply and subtract. The quotient slot, following branch decisions,
frame layout and native return ABI are unchanged.

The compiler's alternate -1 edge does not execute IDIV. It explicitly
sets RDX to zero in the witness before joining the common store; this edge is
unreachable for the proved positive denominator in this range caller.
The zero-divisor edge and positive-numerator fast path are unmodified.
At the rejoin, incoming RAX and RCX are overwritten before use and the
original arithmetic flags are dead. The old balanced pushes/pops leave the
same stack pointer. Both byte edits and their original binary SHA are checked.

The integer oracle checks the exact status/value/index and includes odd/even
thresholds, cap-vs-EOF ties, negative direction, MIN-step bypass and out-of-path
controls. A wrong-register mutation stores RAX instead of RDX; it must fail.
The untouched executable is also copied byte-for-byte as a timing control.
Thread CPU timing excludes setup/warmup, uses the same fixed mode and both
results feed the same checksum. The padding jump is part of the experiment,
so the measurement is not the latency of a fused compiler lowering.

A proper compiler pass should model quotient and remainder as two results
of one checked divide. Admit only the same SSA value generations and same
width/signedness, preserving signed overflow/divide-by-zero behavior,
with each live value assigned or spilled before a clobber. Do not reuse a
register value across another divide, call, write or unproved control-flow join.

For generalization, the x86 AST bridge already has separate checked
`/` and `%` emitters in `selfhost/native/ncodegen.syl`. Preserve
the language's MIN/-1 quotient wrap and zero remainder, and keep the
zero-divisor trap at its original evaluation point. A typed lowering can
start with two observations of the same immutable i64 SSA operands, with no
intervening write/effect, before considering the broader multiply/subtract
pattern. The admitted form must also prove exact intermediate semantics.

## Recorded run
AMD EPYC 9V74 CPU 2. The affected region executes two instructions instead
of twelve and makes one frame reference instead of four. 3,470 exact native
checks, including 287 input tuples that traverse the changed path. The
wrong-register mutant disagreed on 120 of those inputs. An independent Astra
check confirmed the exact jumps and 44 additional native results across both
modes. The 432 timing rows include a byte-identical copy to expose noise.
No performance-floor pass or default change is claimed.
