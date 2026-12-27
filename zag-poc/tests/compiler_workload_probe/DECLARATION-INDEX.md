# Reuse the declaration index, not another scan

On the bootstrap route, call argument planning repeatedly searches the
same flattened declaration list by function name, then indexes inside the
matching parameter list. The earlier phase diagnosis stalled in AST
emission, not assembly. Reuse the existing inline declaration map when
it was built from the identical frozen, expanded declaration array.
A positive unique entry selects the same declaration; an absent key
cannot have a parameter. A duplicate key must retain the original
ordered scan: a short first declaration can lack parameter 1, which
the old logic then takes from a later declaration. Disabled index modes
still use the original query. No changed source semantics, separate
index allocation, or performance claim for this design alone.

From the Zag project root, compile and run the focused lookup tests:
`./znc --no-analyze --no-foreground-cache --no-zagd selfhost/native/call_decl_index_test.zag -o /tmp/zag-index-test`.
The cases include externs, missing functions, duplicate declaration
order with differing arities, and lookups beyond the end.

Build a focused candidate driver as in ../direct_call_probe/INLINE-WORD.md.
Compare the candidate driver against the old inline driver using
`run.py` with the same compiler source, and the arithmetic oracle
with `--same-code`. The candidate may then attempt a distinct first
full driver source build via
`taskset -c CPU python3 tests/compiler_workload_probe/stage1_trial.py CANDIDATE_FOCUSED_DRIVER NEW_DIR`
from the Zag project root. This builds the full `znc.zag` through the
new AST bridge rather than restarting the identical timed-out stock
seed run. It fingerprints sources, caps wall time, records peak RSS
and tests the resulting executable. Its route is experimental, not a
release fixpoint or an enforced 1 GiB memory run.

## Focused result and full-driver trial

The 48 lookup checks passed. The 357 arithmetic oracle cases matched;
all six emitted compiler-workload executables were byte-identical.
The original inline driver was 10.80 s median and the experimental
driver 10.85 s across three alternating, pinned pairs. No speed win
established. Both the earlier allocation guard and this index change
are present in the experimental driver; this is not a single-variable
timing for the index.

The longer full-driver source trial starts only after exact binary
parity on the focused check. This is a different bootstrap route,
testing whether the focused compiler can produce and smoke-test a
full CLI. Do not install or promote it based on the small A/B; an
ordinary seed comparison and a clean fixed point remain separate.
