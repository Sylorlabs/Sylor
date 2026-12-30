# Byte comparisons on Apple Silicon

The ordinary optimized Darwin arm64 backend lowers short literal equality,
same-variable literal alternatives, dynamic slice equality, ordered slice
comparison and counted memory comparison. It shares the existing
`acall_policy` exclusions for `--archimedes=off`, checked safety, memory
sanitization, debug, hot patching and other targets. No new CLI switch,
foreign library or CPU extension is needed.

In the starting selfhost tree, including tests, there were 6,185 textual
`@strEq(` occurrences. A conservative same-line pattern with a simple first
argument and a quoted second argument matched 5,164. There were 843 lines
containing two calls separated by `||`. These are source frequencies, not a
profile. They motivated treating literal and dynamic comparisons separately.
Arbitrary source loops are unchanged.

## Proof and assumptions

- A direct literal uses the existing decoder, including embedded NULs,
  escaped bytes and UTF-8. The compiler restores the temporary data length
  before lowering the left operand. The right operand has no effects and
  its address never escapes the comparison. An ordinary `[]u8` local uses
  its inline or indirect frame slot. Other left operands use normal
  expression lowering exactly once. A length mismatch returns false before
  dereferencing the payload. Zero length needs no payload access.
- For decoded length 1 through 16 choose the greatest power of two
  `w <= min(n,8)`. Since `w <= n <= 2w`, the intervals `[0,w)` and
  `[n-w,n)` cover exactly `[0,n)`. Matching both little-endian words is
  necessary and sufficient for byte equality. Coincident loads need only
  one check. For eight-byte constants starting the accumulation with the
  signed most significant byte keeps all intermediate integers in i64,
  including the bit pattern with just bit 63 set. Longer literals retain
  the dynamic implementation.
- For two through sixteen direct alternatives of the form
  `@strEq(s,"...") || @strEq(s,"...")`, only an identical local identifier
  qualifies. No call, indexing, field evaluation, conversion or write occurs
  between observations. At most one length group can succeed. Its words
  are loaded once, and each alternative compares its own head and tail
  together. A rejected tree uses normal short circuiting. Independently
  eligible subexpressions can still specialize.
- The dynamic common prefix has length `n`. Equality rejects unequal
  lengths, ordered comparison takes the shorter length and raw memory
  comparison uses the count. Nonpositive counts read no payload. Below
  eight bytes a descending count bounds a byte loop. For `n >= 8`, at
  start offset `p` maintain `delta = n - 8 - p`. Read a word while
  `delta > 0`, advancing `p` by eight on equality. At exit
  `-7 <= delta <= 0`, so the last word starts at `p+delta = n-8` and
  ends at `n`. Every previously compared byte was equal. Overlap cannot
  alter which mismatch wins, and no padding or pre-alignment read occurs.
- For unequal words on little-endian arm64, the least significant set bit
  of `a XOR b` is in the earliest differing byte. Reversing bits and
  counting leading zeros gives this bit's index. Dividing by eight selects
  the byte within the word. Two unsigned loads and subtraction preserve
  the exact difference in [-255,255]. Equal prefixes yield the original
  signed length difference for ordering, zero for raw comparison or one
  for equality.
- Inputs must describe ordinary readable memory for the compared range,
  with stable bytes for the duration of the comparison. Unaligned scalar
  loads are supported on Darwin arm64. Wider reads are inappropriate for
  device registers, volatile observations, racing writes or invalid
  counts extending beyond accessible memory. No such contracts are
  introduced for explicit user loops. The runtime uses only caller-saved
  registers, makes no calls and changes no stack state.

## Replay

Run from the project root on Apple Silicon. The first command only needs
a patched compiler. For the second, build both compilers from the exact
before and after trees with the same Sylor seed and options.

```sh
ZNC=/absolute/new bash tests/run_abyte.sh
BASE_ZNC=/absolute/old ZNC=/absolute/new ABYTE_TIMING=1 bash tests/run_abyte.sh
```

The suite compares exits and stdout with independent expectations and
the off path. Tests include side effects, mixed subjects, escapes, high
bytes, duplicated keys, crossed head/tail pairs, strict prefixes and
aliases. A first-party Sylor Mach-O reader counts BL, halfword loads and
RBIT in the emitted test text. Four two-byte alternatives should share
one halfword load. The two ordered runtime routines should each contain
one RBIT. Debug and hot builds exercise the fallback.

The uninstrumented guard test maps four private 16 KiB pages and denies
access to pages two and four. It checks lengths 0 through 96, every
mismatch position, adjacent mismatches, both orders, eight relative
alignments, exact starts and ends, literal lengths 0 through 17 and a
sixteen-key group. It unmaps the region before returning. Checked and
sanitized configurations use ordinary buffers registered by the runtime.

For a separate compiler workload, use the same patched source for both
stage compilers. Build stage one with the old compiler, stage two with
stage one, then stage three with stage two. Require stages two and three
to match. Provide stage one as BASE_STAGE and stage three as ZNC.

```sh
BASE_STAGE=/absolute/stage1 ZNC=/absolute/stage3 bash tests/run_abyte_compiler.sh
```

Both scripts accept `ZAG_TEST_KEEP_WORK=1`. Timings include process
startup. The scripts use an empty compiler PATH, disable the daemon and
foreground cache, discard one warmup per side and alternate the order.
Every timed application must match off-mode output. Every compiler sample
must produce byte-identical executables.

## Local evidence

Both application compilers were built by the same core34b Sylor seed
from the private before and after snapshots. Here are medians of nine
alternating pairs on one shared Apple Silicon host. Instruction counts
are process totals from Darwin time, rounded to millions. The timing
resolution was one millisecond.

| Workload | Before ms | After ms | Before M instructions | After M instructions |
| --- | ---: | ---: | ---: | ---: |
| 19.2 million keyword classifications | 299 | 54 | 8,437 | 1,313 |
| Equal 65,539-byte buffers | 212 | 28 | 8,040 | 809 |
| Last byte differs, 65,539 bytes | 210 | 29 | 8,039 | 809 |
| First byte differs, 65,539 bytes | 63 | 64 | 1,493 | 1,634 |
| First byte differs, three bytes | 62 | 63 | 1,492 | 1,462 |

The classifier queries four command-line values against fifteen Sylor
keywords, with two hits. The buffer tests make three comparisons per
iteration on two independent file reads. Equal and last-byte cases run
3,600 iterations, first-byte cases ten million. Long common prefixes
benefit most. Early mismatches give essentially unchanged wall times on
these samples and the long first-byte mismatch retires 9% more
instructions. A trial dispatching short dynamic inputs by width
increased instructions on the three-byte case. The final version uses
the byte loop there.

In the separate compiler experiment, the older lowering produced the
first stage from the patched source. The next two stages were byte
identical. Three measured builds with each stage compiler and both
warmups all produced identical executables. The old/new times in seconds
were 12.014/11.696, 10.986/11.151 and 11.026/11.004. Median instructions
fell from 197.645 billion to 194.561 billion. Median wall time rose from
11.026 to 11.151 seconds. These measurements support workload-specific
improvements only. Earlier variants also showed slower build times.
