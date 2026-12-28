# Compiler self-application: resolve each local binding once

This trial targets work the Zag compiler itself does. In native AST
emission, lowering a typed local identifier independently searches the
same lexical environment for its stack displacement and its type (the type is queried
twice), and aggregate values search again for the by-reference flag.
The argument staging path similarly searches by name for displacement
and type. These arrays are columns of one environment record: each
legacy search visits the same names, newest first.

The candidate resolves the latest matching row once, then reads the
required fields directly. The row is used within one emission site, not
cached on source text, AST, across a call that mutates the environment,
or across scope entry, re-let or rebind. Missing and untyped names still
reach the authoritative type and global/closure fallback. The choice
between a saved aggregate pointer and an inline stack address is
unchanged. Thus a typed scalar ID eliminates two of three name searches,
and a known typed aggregate eliminates three of four. Those counts
describe the sites, not measurements for an entire compile.

The same checked-in seed builds the two source-to-ELF drivers from pinned
source with and without the included experimental patch. The focused driver
uses real native lowering, register allocation and ELF emission. The
baseline is also the exact byte-identical artifact from the preceding
popcount trial because that trial did not change production lowering.
This is not a rebuilt ordinary command-line compiler. To reproduce from
two identical checkouts (run the driver build from each checkout's
`zag-poc` directory):

    ./znc --no-analyze --no-foreground-cache --no-zagd selfhost/native/peephole_source_probe.zag -o /tmp/binding-base
    git -C .. apply --unidiff-zero zag-poc/tests/compiler_workload_probe/local-binding.patch
    ./znc --no-analyze --no-foreground-cache --no-zagd selfhost/native/peephole_source_probe.zag -o /tmp/binding-new
    python3 tests/compiler_workload_probe/binding_trial.py /tmp/binding-base /tmp/binding-new --cpu 1 --csv /tmp/binding.csv

The trial takes the user's request literally: the test workload is
`selfhost/native/packed_helper_probe.zag`, which uses Zag's actual parser
and native encoder. It is compiled by both focused drivers, and the
resulting compiler helper must itself compile the same smoke source
to identical machine bytes. Before timing, run native fixtures covering
aggregate-by-reference values, nested shadowing, a re-let changing width,
closure captures, defer and error unwind. Require identical whole ELF
bytes in the regression fixtures and compiler workload, not only matching
stdout. Record timing and peak RSS separately from correctness.

## Verified result

Xeon 8573C, pinned CPU 1, one compiler warmup pair and five alternating
measured pairs. Both drivers are from the same tested source; exact
baseline driver SHA starts `90016f3f`, candidate `80c111ab`. Five native
regression binaries match byte-for-byte and produce the expected results.
All ten compiler helper binaries are identical
(`2bf73d226f37f27f6c3bcd0f23f60356285afb106d2f3582e72ae7ad85bb9946`)
and emit identical smoke code.

| Workload | Baseline median | Candidate median | Paired baseline ÷ candidate |
| --- | ---: | ---: | ---: |
| Zag compiler helper | 13.516 s | 13.739 s | 0.988×, candidate wins 1/5 |
| 96-local stress fixture, 2,304 reads | 269.6 ms | 262.7 ms | 1.031×, candidate wins 4/5 |

Median compiler peak RSS is 114,836 vs 114,888 KiB. Avoiding repeated
lookups is correct here but did not deliver a meaningful self-build speedup
in this experiment. Timings cover the whole focused compile; they do not
identify which phase dominates or whether the local-binding change itself
regresses emission. Keep the backend unchanged; include only the apply-on-
demand patch, fixtures and raw timings. The next prerequisite for a stronger
self-application result is separate timing for parse, generic expansion,
AST lowering, register allocation, peephole and emission on pinned
compiler sources, not assuming one repeated lookup explains the full cost.
No release gate, ordinary CLI build, or fixed-point bootstrap claimed.
