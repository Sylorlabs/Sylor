# Exact binary64 multiplication helper substitution

This research candidate recognizes a unique private direct helper whose
entire body multiplies its two scalar float parameters in declared order.
It accepts plain or realtime helpers, but not arbitrary annotations,
dynamic/object modes, substituted generics or closures, conversions or
different body shapes. It lowers both source arguments once and in order
on the existing expression stack, then uses the exact original SSE2
multiplication and result carrier. It does not replace FSIN, move result
rounding past gain, or change the phase recurrence. Signed zero, NaN
payload ordering and the legacy double carrier for declared f32 matter.

Build both versions of `selfhost/native/peephole_source_probe.zag` with the
same checked-in Zag seed, as in ../direct_call_probe/INLINE-WORD.md.
Then `taskset -c CPU python3 fp_inline_probe.py BEFORE AFTER NEW_DIR`.
This is the focused AST source bridge, not a rebuilt default CLI. The
harness holds the exact original gain/renderBlock code and separately
checks signed zeros, infinities, subnormals and NaN payloads in native
binary128-byte-pair input (two binary64 words). Negative shape examples
must produce unchanged whole ELF bytes. Disassembly must continue to
show FSIN while the following gain call is removed.

All 540,507 original output samples matched byte for byte and still
matched the independent numerical oracle. The 196 binary64 operand
pairs matched exactly, including distinct quiet/signaling NaNs,
positive and negative zero, subnormals and infinities. Swapped operand
order, extra statements and implicit integer conversion kept identical
fallback executables. A separate caller with effectful arguments
retained one evaluation of each argument in left-to-right order.

In 15 shuffled pairs on pinned CPU 1, whole-process medians were
30.29 ms before vs. 28.22 ms after. The median paired speedup was
1.042× (13/15 candidate wins). This isolates a contribution from the
gain-call path and argument staging. It does not compare different
sine implementations and does not make the remaining gap disappear.
No audio buffer or externally supplied source was altered for the
measurement; startup and write syscalls still count.

The separate focused compiler workload had no measured slowdown in these
three alternating pairs (12.29 vs. 11.43 s medians), with identical
produced executable bytes. This small control does not establish a
whole-compiler speedup, protected non-regression, or self-host fixpoint.
