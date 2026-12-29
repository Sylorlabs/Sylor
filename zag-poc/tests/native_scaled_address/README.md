# Full-width scaled addresses: focused x86-64 AST experiment

This experiment only selects native pointer **rvalue** reads of exactly
`*i32` with the native eight-byte stride, in unchecked, unsanitized
lowering. It evaluates base then index exactly as stock, keeps both values
64-bit, and replaces the constant/multiply/add address formation with a
single LEA. The existing load, width, provenance-root copy, and surrounding
branches are not rewritten. No earlier or speculative load is introduced.
In the selected unchecked source continuation, RCX/RDX and ADD flags are
scratch, not outputs of the expression. Equivalence is modulo 2^64, not a
proof that arbitrary unchecked addresses are safe.

The address opcode stores the full index register number with the scale
in the instruction immediate. The 64-bit scalar emitter owns the
REX.X extension and rejects RSP as an index. It reuses the existing disp32
SIB helper rather than adding a compact format. The dedicated encoder
probe byte-compares all 15,360 legal destination/base/index/scale
combinations at displacement -32769 against GNU as, and separately
rejects RSP as index. Encoder-only operand coverage is not a claim that
the compiler may repurpose the stack pointer. The actual source path
uses only fixed RAX/RCX operands.

Run `bash replay.sh /path/to/pinned/zag-poc /path/to/new-scratch`.
The script verifies the pin and seed, uses a scratch source copy, and
does not change compiler defaults. The focused driver uses AST lowering,
scalar register allocation, optimization, peephole and the stock ELF
writer with the experimental x86 opcode. It does not establish CLI route
selection, mixed-vector allocation, Arm64 or self-hosting. No throughput
measurement or C++ parity claim. LEA plus load is still two instructions;
fusing the final memory operand would be a separate experiment.

The actual Huffman decoder body goes from 210 to 206 selected records.
Each of its two MOV/IMUL/ADD triplets becomes one LEA; every other
decoder record, including the remaining-bit checks and the two loads,
is identical. Both modes pass the full 14-test inflate suite and exact
valid/truncated cursor, unrelated two-table, and wide index outputs.
Checked mode produces identical binaries and preserves the overflow
diagnostic; byte reads, i64 reads, and i32 writes also stay byte-identical.
The wide-index fixture actually grows by three selected records after
the other passes, despite a smaller raw stream. This is not a blanket
code-size win or evidence to change the default.
