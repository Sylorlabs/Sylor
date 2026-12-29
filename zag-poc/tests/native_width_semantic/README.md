# Select actual signed dword normalization at semantic boundaries

Opt-in focused x86 AST experiment on b287e04. Ordinary scalar slots
remain qwords. Signed i32 canonicalization currently implements
`((x & 0xffffffff) xor 0x80000000) - 0x80000000`: two MOVABS,
AND, XOR, SUB (29 bytes). REX.W MOVSXD RAX,EAX (3 bytes) produces
the same signed low dword regardless of the upper half. The old sequence
also writes RCX and flags; the new one does not. It is NOT valid as an
arbitrary identical-instruction peephole. Independent machine checks
matched 65,614 input qwords and found explicit live RCX and ZF witnesses
that differ under an unrestricted substitution.

This experiment emits a distinct opcode only at audited source
boundaries: explicit integer i32 cast/widen, integer binary result,
scalar let and plain identifier assignment. The next consumer pushes or
stores RAX (global assignment refreshes RCX). Subsequent comparisons
compute their own flags. We do not change the helper globally, direct
ZIR, aggregate/field/load/narrowing routes, unary lowering, checked or
sanitized builds, or v2. The optimizer models sign extension as a read
of the source and definition of the destination; it preserves flags and
cannot be erased as a self-move. The experimental wrapper introduces an
extra type query for nonsigned types, so no compiler-time improvement
is claimed. Prior compiler_workload_probe work established a local
post-selection proof; this is an explicit typed-source admission test,
not the first sign-extension instruction experiment.

`bash replay.sh /path/to/pinned/zag-poc /path/to/new-scratch`
builds one focused driver from the actual pinned emitter/allocator/
optimizer/peephole/encoder. It is not the normal CLI dispatch,
type-verified release pipeline or self-host. Both modes use the same
driver. Selected counts are static records, not CPU-retired operations.

- 4,265 dirty-qword/edge/random pairs, 34,120 exact arithmetic/cast
  observations per mode; checked images byte-identical. Separate
  shift/div/modulo/comparison/mixed-ABI witness: 34,120 observations
  per mode and seed, including MIN/-1 and dirty high bits.
- Actual ownership-path test: 37,636 exact results per mode, actual
  function body 300→263 selected records. Its previously published
  exact wire hash is unchanged.
- Complete actual lexer: 53,563 exact ordered tokens against stock
  seed, two exact diagnostics; 6,578→5,990 selected records and
  34,177→29,775 text bytes. Timing on lexer is inconclusive,
  and the parser-sized fixture does not clear non-regression.
- Actual unchanged inflater: 14/14 smoke, three malformed-input
  pairs, 285 measured and 30 warmup results exact. Whole clocked
  ELF text 44,007→37,847 bytes. CPU0 dynamic dense median paired
  on/off 0.805 [0.718,0.869], versus same-route [0.986,1.109].
  Fixed dense also improves in this run but overlaps same-route
  noise. Long match is inconclusive; no strict universal floor.
- Matched already-decoded event trace with preallocated output and
  explicit staged copy plan, 570 measured + 60 warmups, exact bytes.
  Long staged on/off 0.695 [0.501,0.825]; paired new Sylor/C++ 1.587
  [0.659,2.363] (not a demonstrated tie or win). Dense legacy on/off
  0.614 [0.461,0.687]; C++ still 4.81x ahead. Dense staged on/off
  0.625 [0.536,0.867]; C++ still 5.41x ahead. C17 also reported.
  GCC -O3 -march=native -flto; libc vs Sylor native memcpy is a
  further attribution difference. Not a full decoder comparison.
  CPU0 is a different pin from the earlier trace report. Tiny timing
  is highly affected by two per-replay timer syscalls. Same-route
  controls address drift but not image layout/alignment.

Do not change defaults on this evidence. The next architectural
challenge is retaining physical width and address identity across
lowering boundaries instead of repeatedly materializing normalized
qwords/spilled temporary pointers; inspect both compiler and unrelated
real consumers. This experiment only gives a physical primitive.
