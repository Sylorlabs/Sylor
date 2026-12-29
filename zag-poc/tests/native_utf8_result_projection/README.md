# Demand-driven result projection on Sylor's bounded UTF-8 validator

Replay: `bash replay.sh /path/to/pinned/sylor/zag-poc /new/output-dir 2`.
Private x86-64 Linux source overlay, no production edit. The checked-in seed
compiles the stock bounded validator and five experimental roles into one
test image. The previous one/eight wrappers leave the rich iterator path
unchanged. The new plain/group/lead variants return the same public triple
but carry only cursor and emitted count between iterations. No intermediate
decoded scalar/width aggregate is built; width remains a local decision.
The decoder, iterator, scalar lookup, and any caller observing scalar
values remain untouched.

- Plain retains checked slice byte reads with no speculative read.
- Group adds the same eight-byte ASCII rule, with no per-block call, after
  both trusted-live byte extent and scalar budget admit it.
- Lead uses the same group rule only after the first byte is known ASCII.
  This avoids a doomed word attempt when the first byte is non-ASCII,
  at the possible cost of rereading an ASCII byte on a successful group.

The direct loop checks negative cap, EOF, cap, recognized lead, full-width
availability, then structural and range conditions. Malformed returns the
same status/offset/count whichever continuation is illegal. Reads here are
from a trusted live immutable slice; changing the order of continuation
reads already proved in range has no externally visible effect. For scalar
steps, cursor+width<=size and count+1<=cap prevent signed overflow; the
eight-wide case guards both subtractions using nonnegative remaining counts.
At EOF an exact cap hit still reports exhaustion. This validates an explicit
rewrite only, not a generic compiler proof or approval to omit observable
return fields. A reusable implementation would need a closed call edge,
immutable-lifetime authority, and a checked demand map for result fields.

The independent Python oracle and guard-page replay from the previous
experiment are extended to direct outputs and BOM/noncharacters as valid
scalars. C17/C++20 use the same bounded contract and group algorithm and
are built `-O3 -march=native` with the timed loop in a separate TU. All
versions use thread CPU time in this replay; warmed single-core CPU2 on
AMD EPYC 9V74. Timing includes the result triple consumption, not file
reads/startup, and very short cases include API ABI work.

| Input | stock (ms) | previous eight (ms) | direct plain (ms) | direct group (ms) | direct lead (ms) |
|---|---:|---:|---:|---:|---:|
| Tiny ASCII | .000622 | .000270 | .000061 | .000038 | .000042 |
| Long ASCII | 3.080 | .140 | .424 | .059 | .103 |
| Mixed log | 3.271 | 1.884 | .652 | .531 | .461 |
| Dense multilingual | 3.025 | 3.384 | .943 | 1.185 | 1.037 |
| Long ASCII, truncated final scalar | 2.743 | .125 | .417 | .047 | .066 |

10,888 exact native triples across 1,361 cases and eight roles, 800 timed
rows. Plain and lead each won all 20 pairs against stock on every tested
workload; group won 19/20 on dense and all others. That is not a substitute
for a larger locked performance floor. Dense favors plain, the log favors
lead, and ASCII favors group. Same-plan optimized C/C++ still led direct
group by ~9.6×/10.1× paired on long ASCII and ~9.1×/9.6× on dense. The
comparison bundles removing the iterator calls, unused decoded scalar
materialization and branch/read simplification; it is not a measurement
of ABI overhead in isolation. The lead control adds a first-byte read
on admitted ASCII groups, so its improvement on dense does not come for
free on ASCII. No default changed.
