# Bounded induction: keep the canonical i32 counter in its qword slot

This opt-in focused x86 AST experiment handles an adjacent
`let i:i32=0` and `while (i < L)`, where L is a positive decimal
literal with at most nine digits. The final node must be exactly
`i=i+1` for that binding. Before it, only value expressions, scalar
i64 local assignments to other bindings, and noncapturing if branches
over the same subset are admitted. Calls, other control flow,
address-taking, new bindings inside the loop, indirect writes and
alternate counter updates are rejected. Checked and sanitized
lowering do not opt in.

At loop entry the slot contains canonical zero. On a taken iteration
the unchanged integer comparison establishes `0 <= i < L`; the
admitted body prefix cannot rebind or write i. Thus the increment
produces `1 <= i+1 <= L < INT32_MAX` and its full-width result is already
canonical. The candidate emits an ordinary load, immediate add and
store at the exact final assignment; it changes neither the allocated
slot nor what is visible outside the loop. The replacement sheds both
redundant normalizations and associated expression-stack machinery.
It is not a change to overflow semantics or a timing attribution to
one instruction.

Do not substitute an arbitrary `i32` variable or ABI formal for the
literal: the pinned backend can pass a noncanonical qword through
`*i32` and into such a formal. The guard controls reproduce this with
physical 2147483648 and refuse the unrelated dynamic-bound loop.
A typed, canonical local bound would need a separate proof.

Run `bash replay.sh /path/to/pinned/zag-poc /path/to/new-scratch`.
The unchanged workload sources are the actual std CRC32 routine
(Adler32 as a neighboring control) and the two fixed-width header
readers extracted verbatim from the compiler's foreground cache.
Python verifies full CRC/Adler values and exact little-endian header
values, including edge offsets and high-bit rejection. This is a
focused source-built driver with scalar register allocation,
optimization and peephole only. It does not change defaults, cover
arbitrary DEFLATE dynamic loops, establish the mixed-vector/CLI
route, or claim a speed result.

Optional `python crc_clock.py SCRATCH CPU` measures actual CRC32
only (not file loading or printing), with GCC C++20 -O3 -march=native
-flto running the same bit-at-a-time recurrence in a 64-bit value.
It uses a same-image off/off control and validates each process's
final CRC. This is not a comparison against a hardware-accelerated
CRC or a table-based algorithm.

Actual CRC32 selected body records fell from 155 to 145; the two
foreground-cache readers went 150→140 and 197→187. The neighboring
Adler32 body remained record-identical. Across 264 CRC inputs and 76
header inputs, both variants match all 6,504 oracle observations per
mode. Ten refusal cases and the checked CRC image are byte-identical.

The 128 KiB dense CRC case did not establish a speedup: paired
on/off 0.871 [0.816,1.037]. The 32 KiB zero-input case was 0.856
[0.660,0.971], but same-route noise overlapped that interval; the
tiny case is likewise not a portable throughput conclusion. GCC
C++20 was still 7.55x ahead on the dense case even using the same
bitwise recurrence. No default change. These 228 measured
and 24 warmup CRC observations all matched exactly.
