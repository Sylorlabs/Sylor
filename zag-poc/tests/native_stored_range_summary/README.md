# Prove a stored-block range once, then summarize four bytes at a time

Run `bash replay.sh /path/to/pinned/sylor/zag-poc /new/output-dir 2`.
The test clones two private encode roles from the previous pinned source-based
experiment. It does not replace production code, compiler defaults or decoder.

- Checked: original slice bounds check on each byte; block-level Adler modulus.
- Span: after checking the whole source range, use a raw pointer cursor.
  In the fused role the destination also passes the existing whole-window
  non-overlap, lifetime and capacity envelope; the provider owns fresh output.
  Existing encoder fallback is unchanged when admission fails. The helper is
  private to the typed callers, not a general API for fabricating descriptors.
- Chunk: after the same span admission, read four bytes, use their four
  prefix sums, and apply them as one ordered checksum transfer. For incoming
  a,b and prefixes p0..p3, the new state is (a+p3,b+4a+p0+p1+p2+p3).
  Preserve old a until b is updated. Width-4 grouping is scalar, not SIMD.
  Each leftover byte is processed once with the same recurrence. Reduce at
  the same 65,535-byte framing boundaries as both controls.

Whole wire (including framing and Adler) and Sylor allocation/capacity/liveness
test on 93 fixtures, including positional impulses at every size 0–32, all 255,
zeros, and varied data spanning multiple stored blocks. Separate native
guard-page test at every length 0–39: source and destination end exactly at
unmapped pages, variable source offsets, nonzero incoming a=b=65,520, checksum-only
does not write, the fused arm writes exactly the payload and preserves sentinels.
These guard tests use a different scalar per-byte-modulo oracle. They do not
authorize alias breaking or wider loads past the proved region.

Timing measures verified generated output extent and two indexed bytes,
encode plus allocate/release, warm and input already resident. GCC C17/C++20
controls use the same four-byte recurrence and order, same framing and
`-O3 -march=native -flto`, with an opaque non-LTO output consumer. Sylor
uses the stock compiler seed and default ISA (not a rebuilt compiler).
CPU2 on AMD EPYC 9V74, 20 rotated/reversed paired blocks. File I/O, process
startup and whole-byte correctness comparisons are outside timing.

| Input | two-pass span / checked | two-pass chunk / checked | fused span / checked | fused chunk / checked |
|---|---:|---:|---:|---:|
| 16 B | 1.028 | .979 | 1.043 | 1.067 |
| 65,535 B | .784 | .654 | .721 | .727 |
| 262,141 B | .756 | .683 | .675 | .668 |
| 2,097,155 B | .846 | .673 | .774 | .679 |

Medians of paired CPU ratios, 800 timings. For the 2 MiB two-pass case the
absolute medians were 11.062/8.443/7.508 ms; chunk/span paired median .830,
16/20 wins, 16th order .964. Same grouping, optimized C17/C++20 still led
Sylor by paired factors 9.85 and 10.15 respectively (0.744/0.709 ms medians).
All 930 complete-output comparisons matched. The tiny protected case
could not establish noninferiority (fused chunk 9/20 wins), so no default.
Fused chunk still loses to two-pass chunk on the large random case. This
benefit earns a compiler-proof candidate on separate code, not a set of
format-specific exceptions. A future region rule must preserve check/error
ordering, mutation and owner lifetimes, overflow and all reachable tails.
