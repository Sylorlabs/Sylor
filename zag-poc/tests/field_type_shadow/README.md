# Can native lowering reuse a field type?

Research on renamed-main compiler source pinned at
`b287e04fe118595f577f877fae29f70bb87a8133`. No compiler default or production
source change. The focused source driver runs the parser, effects and raw ZIR
verification; it is not the whole CLI, not the CLI typed checker, and not a
full self-build.

The expensive operation under study is the ordinary native field **type**
query: infer the base, find the selected struct, scan its members and
normalize the result. This experiment is observational. The sidecar can
never change the emitted code; raw ZIR proposes a bounded row, then native
code compares it with the actual answer **after** running the old resolver.
Address lowering, member offset/layout, field width and ABI decisions stay
on their existing paths. This does not measure a speedup.

## A real unsafe shortcut

The stock compiler's raw ZIR display for `scope-restore.syl` claims complete
coverage and exact source origins. Nonetheless, its field read after the
branch still uses the branch-local `Alternate` value and its `i64` member.
The native compiler restores the outer `Base` parameter, whose member is
`i32`. The inverse collision in `scope-narrow.syl` labels the post-branch
read `i32` when the actual outer value is wider than 32 bits. That
program is caught by incomplete ZIR coverage, unlike the first witness.

The capture fixture provides a third check: raw ZIR ignores the optional
capture binding, whereas native reads the inner field when present and the
wide outer field otherwise.

All three programs compiled with the ordinary checked-in tool (analysis enabled)
run correctly through the existing AST bridge and return 42. This is
evidence against trusting raw ZIR annotations for an AST fallback shortcut,
**not** a reported miscompile of today's native compiler.

```sh
python3 scope_control.py /path/to/pinned/zag-poc /tmp/new-field-scope-control
```

Exact original owner, expression and declared member cannot replace lexical
binding authority. Names can be shadowed, native slots can be rebound or
reused, generic expansion can introduce new owners, and source-origin IDs
can be reused by cloned nodes. The raw resolver can walk past a first
same-name struct if the member is absent; native selects the first matching
struct and does not retry another. Raw misses can also become placeholder
`i32`. Reject these, retain the existing fallback, and never use row counts
as estimates of executable throughput.

## Instrumented compiler

The overlay records the original owner and member-expression pointers, the
base expression, active formal ordinal, selected struct declaration,
member ordinal and scalar type. Formal stamps in native slots are retired
with scope and cleared on rebinding. The native pass recovers its own
winner on the old path before it compares any row. A source origin ID is
logged for diagnosis, not used for identity. The retained rows are capped
at 1,024, and an unmatched query stays legacy. This is a deliberately
conservative test: even a valid raw `bool` row can refuse when native
normalizes it to `i32`.

```sh
bash build.sh /path/to/pinned/zag-poc \
  ../compiler_workload_probe/sylor_source_route.syl /tmp/new-shadow-source
taskset -c 4 python3 compare.py /path/to/pinned/zag-poc /path/to/base-source-driver \
  /tmp/new-shadow-source/field-shadow-driver /tmp/new-shadow-pairs
python3 summarize.py /tmp/new-shadow-pairs
```

The baseline driver and its provenance are described in
[compiler source routes](../compiler_workload_probe/SYLOR-SOURCE-ROUTES.md).
The ARM encoder smoke and optimizer test are compiled and executed as
x86-64 programs; the former runs an AArch64 encoder and checks its first
BL's high byte (148), the latter runs the ARM optimizer's built-in
assertions. Neither requires emulating an ARM CPU. Small controls cover
typed declaration identity and field ordinal, wider-than-32-bit values,
scoped shadowing and capture, aliases via ordinary local copies, pointer
and nested field paths, bool normalization, and separate generic owners.

## Result: no rows certified

All 12 paired x86-64 ELF files were byte-identical. The ten small programs
returned their independent result (42), ARM encoder smoke returned 148,
and the ARM optimizer reported zero failures. The untouched baseline was
the pinned-source focused driver; source SHA-256 and executable results are
recorded by the repo source-route note and in `elf-parity.log`. The
instrumented driver SHA-256 was
`e0621ce35ad183214a5556ac37488d471c3a6a00469410f1fd42c58221d08926`.

Across these runs, the old-path query found the same expression pointer
for all **372 retained rows**, but **none** passed all comparisons
(**0/763 queries** with a matching row). The real encoder function
`a_encode_one_mode_err` accounts for 310 of the rows and 643 of those
queries. This includes unexpectedly refused ordinary positive controls
such as `Pair.hi`, so the result does **not** establish that reuse is
impossible or that the guard isolated the intended mismatches. The trace
does not separate declaration-winner, owner, normalization and live slot
mismatches. The next experiment isolates these predicates on the smallest
positive control before running a larger compiler probe. No lookup was
bypassed, no performance uplift was measured, and defaults are unchanged.

Raw sidecar logs are in `native-shadow-trace.txt.gz`. They are not
application output. The separate, broader ARM source-driver baseline did
not finish in its 120-second bound and was excluded from the paired suite.

## Follow-up: fixed the witness channel

The all-refused result above was an instrumentation failure. A minimal
native probe of the same resolver and observer showed that the legacy
struct lookup succeeded but the `**Node` out-parameter did not deliver
the matching winner in this path. The other nine guard checks passed.
Publishing the winner into the `decl` field of a witness record fixed this
(one true site agreed); corrupting just that winner was correctly refused.
This is not a claim about all pointer-to-pointer writes.

The boxed driver reproduced the positive handoff on real compiler source:

| x86-hosted compiler workload | Exact matching sites | Matching type queries | All ordinary type queries |
| --- | ---: | ---: | ---: |
| AArch64 encoder smoke | 322 | 669 | 865 |
| AArch64 memory-offset encoder contract | 322 | 669 | 920 |
| AArch64 optimizer | 42 | 84 | 336 |

The first two exercise the same encoder sites, not 644 distinct sites.
All thirteen ELF, compiler-route, and native result comparisons matched
the baseline. Optional capture refused both queries using the wrong
binding and accepted the one after scope restoration. Bool normalization
also refused and continued on legacy. The candidate still does not
skip any lookup; these are shadow counts, not compiler speed metrics.
No production change. See `boxed-verified.log`, `boxed-facts.csv.gz` and
`boxed-build-provenance.json`.

```sh
# build.sh now defaults to the corrected witness; set MODE=original-shadow
# to reproduce the earlier all-refused experiment.
bash build.sh /path/to/pinned/zag-poc \
  ../compiler_workload_probe/sylor_source_route.syl /tmp/new-boxed-source
bash verify.sh /path/to/pinned/zag-poc /path/to/base-source-driver \
  /tmp/new-boxed-source/field-shadow-driver /tmp/new-boxed-verification
bash diagnostic.sh /path/to/pinned/zag-poc \
  ../compiler_workload_probe/sylor_source_route.syl /tmp/new-diagnostic-source /tmp/new-diagnostic-result
```
