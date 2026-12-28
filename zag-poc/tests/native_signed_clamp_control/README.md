# Signed clamp code-generation control

The clamp is `max(lo,min(x,hi))` including inverted endpoints. Both source
forms implement it without arithmetic overflow, extensions, or aliasing.
Run `bash test.sh` on the recorded platform (GCC 14.2.0, x86-64 Xeon 8573C,
`-O3 -march=native`). It checks 66,265 triples, including exhaustive selections
from nine boundary values, against a third expression of the spec. The
register orientation may differ across compiler/toolchain versions; this
test checks the exact recorded control.

C and C++ compile the decision tree to identical bytes. Both compilers'
branchless min/max form also uses the same six instructions, though the C
frontend uses a different register orientation in that form on this target.
Both avoid materialized booleans, control jumps and stack use.

`example.syl` is the equivalent decision tree as an ordinary historical
Linux seed input, **not** an integrated synthesis claim. Compile/run and
inspect it using `bash sylor.sh /path/to/pinned/zag-poc/znc`. The helper's
selected stream still materializes conditions and compares their booleans
before jumping. The evidence is structural; this standalone scalar example
does not give a throughput ratio or establish a general C/C++ winner.
