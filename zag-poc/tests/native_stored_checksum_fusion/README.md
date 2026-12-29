# Stored zlib: checksum scheduling versus traversal fusion

Replay on x86-64 Linux with
`bash replay.sh /path/to/pinned/sylor/zag-poc /new/output-dir 2`.
Append `--verify-only` to skip timing. Production files are not changed.

The pinned real `zlib_store_encode` remains an exact source control in the
same Sylor ELF as three private clones. They keep the same output owner,
capacity, headers, stored block boundaries, failure limit, and wire format:

- Stock: byte appends, then Adler with two reductions per byte.
- Bulk: existing guarded memcpy, then stock Adler.
- Two-pass: that same memcpy, then Adler with two reductions per block.
- Fused: one byte traversal per block for copy + Adler, with the same
  arithmetic and reduction cadence as two-pass. Guard refusal leaves the
  original append path and calculates the incoming block Adler separately.

Reducing at a stored block boundary preserves the residue of both running
sums. For up to 65,535 bytes, incoming a,b <= 65,520 and x <= 255,
the largest unreduced b is bounded by
65,520 + 65,535*65,520 + 255*65,535*65,536/2. The arithmetic therefore fits
signed 64-bit; initial state is (a=1,b=0) and is carried across blocks.
Two-pass skips the empty block's no-op reductions; fused executes them.

Independent Python builds the complete wire, verifies zlib decompression,
and compares every byte for 23 fixtures × eight binaries/roles (including
empty, all-zero, all-255, pseudorandom, and multiple block boundaries).
All four Sylor roles also matched status, exact capacity, live while owned,
allocation count, and post-free release. A separate native witness tests
overlap, source/destination bounds, negative and zero extents, an adjacent
touching window, copy and exact checksum. Oversize API rejection is source
unchanged but not exercised here.

Warm CPU clock on AMD EPYC 9V74, pinned CPU 2; 16 rotated/reversed paired
blocks per case, 512 rows. Allocated encode, extent and two indexed byte
observations, free; no process start, input file read, whole-byte validation,
disk writes or decode in timing. The C17/C++20 controls share source and
match the reduction schedule and framing (GCC 14.2 `-O3 -march=native -flto`).
They link a non-LTO output observer, preventing removal of unused output
bytes. Sylor uses the stock checked-in seed, default CPU selection, not a
rebuilt compiler or Freedom. Runtime/allocator and target tuning differences
are included; the ratio does not isolate compiler costs or ISA effects.

| Input | two-pass/stock | fused/two-pass | two-pass/C17 | two-pass/C++20 |
|---|---:|---:|---:|---:|
| 16 B | 1.225 | .831 | 246.540 | 266.815 |
| 65,535 B | .231 | 1.357 | 9.757 | 8.539 |
| 262,141 B | .224 | 1.542 | 9.093 | 9.486 |
| 2,097,155 B | .257 | 1.507 | 7.715 | 9.383 |

Ratios are medians of per-block CPU ratios. Small input is allocation- and
call-dominated and timing spreads are wide. All 16 pairs favored two-pass over
stock on each larger input; median absolute CPU time for 2,097,155 bytes was
47.64 ms stock, 11.42 ms two-pass, and 16.94 ms fused. Reject fusion as a
default: it loses 13 to 14 of 16 on each larger input. Reject defaulting the
full two-pass candidate on this evidence too: the protected tiny input did
not hold. There is no general C/C++ ranking from this sample.

Disassembly of this Sylor ELF (`objdump -D -b binary -m i386:x86-64 -M intel`)
shows the checksum-only loop at file offset 0x1f29–0x2073 moving both Adler
accumulators through frame slots every byte; copy+checksum at 0x1d73–0x1f23
keeps those plus a byte temporary and indexed destination store. In the C17
binary both hot recurrence states stay in GPRs; the copy arm is still a scalar
load/store loop, and the separate path still calls memcpy. Stock Sylor uses
two idiv per byte; the block form uses two per block. That accounts for real
work differences, not their exact share of the speed gap. Useful next
counterfactual: emit both block loops with register-held state and matched
guards, before trying an ordered vector summary or widening copy stores.
