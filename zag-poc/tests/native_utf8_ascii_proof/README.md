# Bounded UTF-8: one exact ASCII observation for eight scalars

Linux x86-64 research witness. Run
`bash replay.sh /path/to/pinned/sylor/zag-poc /new/output-dir 2`.
The script retains the pinned actual standard-library validator unchanged and
clones only the bounded function in a private overlay; no default is changed.

For a ready iterator, the admitted step requires at least eight live remaining
bytes **and** eight remaining scalars in the caller's budget, with nonnegative
index and emission count. Masking 0x8080808080808080 after a single supported
x86-64 unaligned eight-byte load certifies that every lane is one valid ASCII
scalar. The only changes on success are +8 to index and emitted. The decoded
scalar values are not observed by the validator. A failed mask or short budget
takes the original iterator at the original byte, not at the end of the word.
A one-byte shortcut tests eliminating the ordinary iterator work separately
from grouping. This is for immutable/live trusted slices, not pointers supplied
by untrusted callers or a license to read inaccessible storage.

Preserves negative limits before EOF, then EOF before limit, then limit
before the next scalar. For actual continuations, original full-width
availability precedes checking malformed continuation/range. Thus E2 41
reports truncated, while E2 41 80 reports malformed at the same index.
The independent oracle uses Python strict decoding for a single complete
scalar after classifying lead/required width to reflect those API distinctions.

Native cases cover min/max count, malformed prefixes, all 1–4 byte widths
across lane boundaries, limit masking a later invalid byte, exact EOF,
sampled random bytes and NUL/DEL. An adjacent PROT_NONE page tests read ends
at every length 0–47, all budgets 0 through n+1, and an incomplete final lead.
Disassembly of the native overlay shows a single 64-bit memory MOV at
file offset 0x4c03, followed by a mask; no wide load is asserted on other ISAs.

GCC C17/C++20 same algorithm comparison uses defined unaligned memcpy-to-word,
with the validator compiled as a separate TU (no LTO) so repeated calls cannot
be elided by harness compilation. Outputs are independently checked, including
exact status, count and byte offset. Benchmarks pin CPU2 on AMD EPYC 9V74 and
measure warmed validate plus consuming all three scalars, not reading inputs
or starting the process. Sylor uses the existing checked-in compiler seed.

| Input | stock (ms) | one (ms) | eight (ms) | eight/stock paired |
|---|---:|---:|---:|---:|
| 12-byte ASCII | .000888 | .000398 | .000351 | .499 |
| Long ASCII | 4.280 | 1.847 | .204 | .048 |
| Mixed log | 4.995 | 2.590 | 2.303 | .474 |
| Dense multilingual | 3.704 | 3.601 | 4.327 | 1.210 |
| ASCII then truncated lead | 4.549 | 1.720 | .159 | .037 |

1,280 test conditions × five native roles, all 6,400 exact results; 500 timed
rows. The long ASCII result is ~21× faster than stock but C and C++ are still
~26× faster in these pairs with the same 8-byte algorithm. In the Sylor binary
the grouped path calls a helper (0x59be) and moves parameters through stack
slots even for this admitted fast iteration; this diagnoses extra work,
not its exact cost share. Dense multilingual lost 16/20 pairs, so do not make
this the default. Candidates that only make ASCII faster without protecting
non-ASCII are not successful default optimizations. A follow-up should
separate unsuccessful-probe work from the admitted span and measure the
short and non-ASCII protected cases.

The Sylor probe uses thread CPU and the C/C++ harness uses process CPU;
all timed probes are single-threaded. The ordinary APIs also return
different-sized records, so very short cases include ABI differences.
