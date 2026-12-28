# Where Zag spends time compiling its own code

This is a diagnostic, not a compiler default change. The included patch
adds sparse monotonic-clock markers to the **same** focused source-to-ELF
route used by the prior compiler-on-compiler trials. It does not retain
the IR, change ownership, enable reporting, or change optimization mode.
No markers are added within a function or declaration loop. Each marker
writes a fixed three-i64 record to stderr. The harness checks record
count, tag order, monotonicity, and exact ELF bytes against an
uninstrumented control. Timestamp overhead is bounded by the separately
measured paired wall-time control, not assumed free.

The top-level bins are source read, parse/import resolution, native
lowering, register allocation, Freedom, peephole, encoding, and ELF write.
Within native lowering, mark numeric-runtime scans, generic inference,
generic expansion, symbol collection, body preparation, body lowering,
and runtime/cleanup. These are disjoint elapsed bins: process startup
and uninstrumented slack are separately recorded; their sum reconciles
to wall time. CPU time and RSS are process-level only.

From identical checkouts at the experiment's pinned base, run from
`zag-poc` on Linux x86-64:

    ./znc --no-analyze --no-foreground-cache --no-zagd selfhost/native/peephole_source_probe.zag -o /tmp/phase-base
    git -C .. apply --unidiff-zero zag-poc/tests/compiler_workload_probe/phase-trace.patch
    ./znc --no-analyze --no-foreground-cache --no-zagd selfhost/native/peephole_source_probe.zag -o /tmp/phase-profile
    python3 tests/compiler_workload_probe/phase_trace.py /tmp/phase-base /tmp/phase-profile --cpu 1 --pairs 4 --csv /tmp/phase.csv

Workload 1 compiles Zag's own `packed_helper_probe.zag` (parser and native
encoder), then runs its generated helper to check the same smoke machine
code. Workload 2 compiles Zag's distinct `packed_pixel_probe.zag` backend
fixture as a holdout and checks the resulting whole ELF. No measurement here
is a full self-hosting rebuild or a GCC comparison.

## Decision this trace is meant to inform

Symbol collection does two repeated name searches across collection and
body entry, but the standalone collection portion must first be large
enough to matter. Body lowering is still a broad phase: it includes
stack-frame sizing, per-function metadata preparation, and instruction
generation. One concrete repeated operation in that bucket is independent
of label lookup: each non-leaf function creates two vectors for the entire
program's symbol names and return types, uses those vectors read-only
during its frame scan, then frees them. A narrower follow-up should measure
that preparation separately, then test reusing a view of the authoritative
symbol table. Keep both the first-match and last-match lookups unchanged
where used. Don't infer the cost share from inspection alone.

## Verified result

Pinned CPU 1 on Xeon 8573C; one warm-up and four paired, randomized
orders for each input. Driver hashes start at `90016f3f` (base) and
`fb97f820` (profile). Each workload's ELF bytes match the control
in every pair; the parser/encoder helper also emits identical smoke
machine code. The trace came from the checked-in seed building the
focused driver. No production instrumentation is installed.

| Region (medians) | Parser/encoder helper | Pixel backend holdout |
| --- | ---: | ---: |
| Paired profile wall | 11.337 s | 11.785 s |
| **Body lowering** | **9.256 s** | **9.780 s** |
| Peephole | 604 ms | 605 ms |
| Parse/imports | 462 ms | 471 ms |
| Freedom | 348 ms | 341 ms |
| Register allocation | 255 ms | 254 ms |
| Encode | 160 ms | 163 ms |
| Generic inference + expansion (sum of medians) | 143 ms | 150 ms |
| Symbol collection | 5.55 ms | 5.80 ms |

Body lowering accounted for 81.9% and 82.8% of wall time (paired
per-run shares). Unattributed process time was about 5–6 ms.
Uninstrumented wall medians were 11.254 s and 12.257 s. The paired
profile-minus-control median was +83 ms on the first workload and
−363 ms on the holdout; this small run does not give a precise
instrumentation overhead, and the faster holdout is not a speedup
claim. It is enough to distinguish seconds in body lowering from
milliseconds in symbol collection. Preserve the production build,
profile inside the dominant region, and test frozen-context reuse there
before spending another pass shaving the separate collection loop.
