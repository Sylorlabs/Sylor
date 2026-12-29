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

## Whole-inflate timing and a do-less-work follow-up

After replaying the focused build, run `python inflate_clock.py SCRATCH CPU`
and `python peek_clock.py SCRATCH CPU`. Timing includes the entire
inflate call (allocation, table build, decoding and trailer checksum).
It excludes caller release, input/output file I/O and validation. Each
process's final repetition is checked byte-for-byte with the Python zlib
fixture, plus exact success offset/status. Each trial has 285 recorded
observations, 30 warmup observations and three untimed rejection pairs
(APIs can return identical partial bytes on failure). Off/on are two
ELFs from the same focused driver; an off/off alias in each randomized
block tracks environmental noise. No C/C++ throughput comparison here.

The scaled-address-only trial has **no reliable win** in any fixture.
The same-route control is noisy. These timings apply to the module-wide
narrow i32 read gate, not just the two loads in the decoder.

The follow-up changes how Huffman peek gets its bits: a single bounded
window touches exactly the intersecting byte positions, up to three,
then projects the requested bit range. It does not advance the cursor
or borrow lookahead from the trailer. Outside that window contract it
uses stock. One native differential probe matches 1,873,536
pattern/cursor/limit/width checks, including partially visible bytes,
zero-bit and exhausted windows, and width 16 fallback; both full smoke
and cursor fixtures still match. Address optimization is off on both
sides of this second trial.

With the window, literal-heavy dynamic input took 0.502x the stock
time [0.429,0.668], 18/19; the same data in a fixed Huffman stream took
0.588x [0.455,0.778], 17/19. The long-match case and stored control
were inconclusive and do not certify a protected performance floor.
These are exact-output workload results on one machine, not compiler
defaults, nor a claim about all compressed inputs.

## Full decoder: use existing capacity for back-reference copies

`python match_clock.py SCRATCH CPU` holds the guarded peek-window
prototype on both sides and address folding off. At the unchanged
distance and output-limit checks, copy the initialized history seed,
then double the produced prefix using disjoint copies. Publish length
once only when capacity already covers the match. On any required
growth, keep the old byte loop and allocation schedule. A single
memmove is incorrect for self-referential DEFLATE matches.

Both actual decode modes passed all 14 smoke checks, exact final output
in 285 timed and 30 warmup processes, and three additional rejection
pairs. A direct native oracle matched 6,144 distance/length/capacity
cases (all lengths 3–258, 12 distances up to 32,768; growth plus fit
with sentinel tail). This is a research candidate, not a default.
The long-match fixture took 0.627x [0.483,0.935] of the prior peek
decoder time, winning 15/19; the same-route interval was [0.879,1.348].
Other fixtures did not clear the protected floor (tiny point estimate
1.221x, inconclusive). No matched C/C++ timing has been run.

`python match_trace.py SCRATCH` collects work counts outside timing.
The 253-byte input generates 254 matches covering 65,501 bytes. The
capacity gate admits 246 matches (63,437 bytes) in 984 disjoint copies;
eight matches (2,064 bytes) still use stock growth. These are counts
of copy calls and bytes, not time or a claim about hardware instructions.

## Matched optimized C/C++ control: decoded-event replay only

Run `python trace_replay.py SCRATCH CPU` from the populated match-clock
scratch, then `python trace_events.py SCRATCH`. The timing driver
compares identical three-qword operation records, including packed-byte
literal writes and original logical capacity-fit decisions. The
capacity schedule is recomputed and verified while preparing the trace.
An independent real-decoder logging run then reconstructs the measured
wire hashes from actual literal symbols and match events, rather than
trusting the initial reconstruction from stock output gaps.

The timed paths replay into the same preallocated byte-buffer plan.
They **do not measure** parsing, checksum, allocation, capacity checks,
real relocation, or production ArrayList calls. A growth-marked event
keeps the byte loop but no physical growth takes place. The executables
are harnesses for prevalidated traces, not general-purpose decoders.
Every sample checks returned size per repetition and byte-exact output
for the final repetition (513 recorded, 54 warmup, all exact).
Both C controls use GCC 14.2 -O3 -march=native -flto. Both call libc
memcpy; Sylor calls its native runtime. This matches the algorithm and
observable work, not the runtime library, and thus is not a pure
compiler-codegen or full-decoder comparison.

The long-match trace's staged/legacy ratio was 0.071 in Sylor (19/19)
and 0.433 in C++ (18/19). Despite the removed work, optimized C++ was
still 2.12x faster on the same staged long-match trace
[1.49,3.57]; it was 7.32x faster on the literal-heavy staged trace
[5.24,10.06]. This projected replay is much narrower than the separate
1.59x whole-Sylor-decoder speedup. The wide control intervals and the
non-wins on tiny/literal-heavy prevent a default change. The numbers
cannot attribute the gap solely to memcpy: for example, the complete
Sylor replay body still has 49 frame-relative qword loads and 17
frame-relative qword stores (static counts, not retired instructions).
