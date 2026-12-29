# Isolating two codegen costs in the actual stored-zlib probe

Replay with `bash replay.sh /path/to/pinned/sylor/zag-poc /new/output-dir 2`.
This is a diagnostic on our exact reproducible test ELF, not a production
rewriter, compiler feature, bootstrap or change to `std`.

- **probe/aa** are byte-identical. They estimate timing spread.
- **gpr** moves only the two private whole-word checksum accumulator slots
  into previously dead caller-saved r9/r10 after the original parameter save.
  Three reads and two writes per byte become register moves. The index, byte
  temp, input and output addresses, alias and bounds checks, framing, allocation,
  rematerialization, reduction cadence and call ABI are unchanged. Substitution
  fits at the original address via one 4-byte NOP after each shorter move.
- **width** keeps the accumulator stack slots. On both backedges, the two
  adjacent signed 32-bit canonicalizations of the incremented index
  `C32(C32(x))` become one `movsxd rax,eax` and a jump over padding. The
  normalization never changes the low 32 bits; it writes only a deterministic
  sign copy into high bits. Applying it twice is therefore redundant for all
  64-bit operands. The old flags are dead before the next compare. This does
  not dispose of other relevant width operations.
- **both** makes both substitutions; throughout all images the file size,
  function/table locations, guard checks and loop edge targets stay the same
  (apart from the new local jump over now-unused padding). The instruction
  and target hashes refuse any changed input ELF; this is not generalized
  pattern matching. The normal division never calls the zero-divisor handler
  because the divisor is the same literal 65521. That handler also does not
  modify r9/r10. Callee-saved registers are not reassigned.

280 native pairs (28 input fixtures × five images × fused and two-pass)
matched whole Python-composed wire, independent decompression and all
reported Sylor allocation/liveness fields. Replay also rejected a changed
ELF and caught a deliberately wrong register on the carry into block 2.
Do not mistake an empty first block for a useful witness against that mutant:
the old copy flag happened to equal the first block's incoming a=1.

800 warm timing rows, AMD EPYC 9V74 CPU2, 20 balanced blocks per case. Timing
scope is the prior encoder probe: encode/allocate, extent + two indexed byte
observations, free; no file reads/write, startup or whole-byte oracle.
Ratios below compare against its own unaltered role, median of pairs:

| Input | two-pass GPR | two-pass width | two-pass both | fused GPR | fused width | fused both |
|---|---:|---:|---:|---:|---:|---:|
| 16 B | .911 | .911 | .961 | .987 | .896 | .918 |
| 65,535 B | 1.018 | .910 | .829 | .903 | .891 | .824 |
| 262,141 B | .962 | .943 | .782 | .976 | .918 | .958 |
| 2,097,155 B | 1.197 | .971 | .816 | .864 | .871 | .867 |

At 262,141 B two-pass both won 16/20 (16th order statistic .991),
with median absolute CPU time 1.301 ms original vs 1.050 ms both.
At 2 MiB combined two-pass won only 14/20, 16th order 1.208; register-only
moves were not a stable improvement. Identical-image comparisons show
substantial spread (16th ratio 1.104–1.441 by role/input), so these timings
are directional and cannot pass the protected default gate. This experiment
does not indicate register residency alone explains the much larger C/C++
gap in the previous campaign. Do not combine ratios from different campaigns.

Remaining work is visibly present after both substitutions: full descriptor
and bounds handling per byte, repeated index extension outside the patched
backedge, temporary stack pushes/pops, and scalar load/store. A distinct
candidate would prove the range once for a bounded immutable/live span, use
a guarded bulk lane with an ordered block summary, and compare against the
same-range scalar control and same-plan optimized C/C++. For compiler
integration, track slot ownership and normalized-width/flag facts, not this
checksum function's name or these fixed machine-code offsets.
