# Compose word-leaf plans into their callers

The previous experiment made a single typed arithmetic body register-only.
This trial composes that same body plan into its callers at compile time.
It doesn't hand-rewrite the test programs or assume the helper is pure
just because it is small. The existing exact admission gate must approve
every node; it refuses memory, side effects, branches, calls and uncertain
integer width. The direct argument plan preserves source-order loads and
supplies the same unchanged inputs in the six ABI registers. The body
uses only caller-saved temporaries, touches no stack, and leaves the same
result in RAX. Removing the call and return is the only cross-function
transformation at this boundary. Once composed, the ordinary downstream
passes can reason across what was a call.

The name table rejects ambiguous declarations, the plan is limited to 28
instructions per site and 192 instructions added per compilation, and
dynamic, relocatable-object, checked/sanitized, and edition-2027 builds
retain calls. The existing broad backend does not rely on the prototype.
The budget is a cap on expansion, not a proof of faster code or a policy
that silently lowers a user's protected performance targets.

Reproduce using the checked-in #84 seed to build
`selfhost/native/peephole_source_probe.zag` from 8b181f6 and this result,
with `--no-analyze --no-zagd --no-foreground-cache`. Use the same
`word_leaf_oracle.py`, `run.py`, and `layers.py` driver checks from the
register-first experiment; use `inline_context.zag` to test live arithmetic
and frame values across inline sites and an effectful call. This is native
source codegen evidence, not a rebuilt ordinary CLI.

## Results

Unchanged source on native x86-64, CPU 1, shuffled whole-process timings
across three seeds. All 112 timed checksums matched independent results.
The 357-case word oracle and byte-identical fallback ELF passed. The
live-frame/effect-order test also matched; run it with
`inline_context.py BASE_DRIVER CANDIDATE_DRIVER NEW_DIR`.

| Workload | Register-only Zag | Composed Zag | GCC -O3 | GCC, calls retained |
| --- | ---: | ---: | ---: | ---: |
| Integer kernel | 26.22 ms | 24.07 ms | 15.91 ms | 18.84 ms |
| Fixed-quality 12-stage RGB | 16.80 ms | 11.04 ms | 6.96 ms | 13.68 ms |

Median paired ratios were 1.086× (13/15 rounds faster) and 1.553×
(13/13). Executable segment size grew by 82 and 91 bytes respectively.
The freely optimized comparison remains the competitive bar. The RGB
test is a synthetic fixed-precision kernel, not live ZagKit rendering.
Keep the size cap and measure compile-time budget separately: the trial
name map and per-function candidate allocation are not proven free.
An ordinary CLI build and broader protected workloads remain unverified.
