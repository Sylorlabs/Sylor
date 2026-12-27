# Direct integer-call argument experiment (native x86-64)

The general AST bridge evaluates every argument to a frame scratch slot,
then loads those slots into native argument registers. This branch builds
a tiny call plan before committing: each candidate argument must be an
exact-width i32/i64 local load or an i64 integer literal. The destination
registers are disjoint, and none of the admitted operations writes memory,
calls any function, or changes the stack or another argument register.
Only internal scalar-return calls with 1–6 arguments are admitted.
No new inference about mutable state is required because each local is
still read in source order. The plan is all-or-nothing: nested expressions,
noninteger/aggregate/foreign calls, and stack arguments keep the old path.
The existing frame pre-scan still reserves spill slots.

Use the same checked-in seed to build `selfhost/native/peephole_source_probe.zag`
from the base checkout and the changed checkout, with
`--no-zagd --no-foreground-cache --no-analyze`. Then run:
`taskset -c 1 python3 tests/direct_call_probe/run.py BASE_DRIVER DIRECT_DRIVER NEW_DIR`.
The harness checks known results, byte parity on a fallback-only program,
and independent checksums. The C++ controls compile the same workload
at `-O3 -march=native`, both allowing inlining and retaining the helper
call. This isolates the cost of marshaling on one program, not general
language performance or an ordinary-CLI rebuild.

## Result on the isolated benchmark

Fifteen shuffled rounds, three runtime seeds, ten million calls per run;
all 60 timed checksums matched the oracle. Median whole-process times:
old Zag 80.52 ms, direct Zag 61.34 ms, GCC `-O3 -march=native` 20.73 ms,
and GCC with the same call kept 23.47 ms. The direct path reduced
stack staging in the loop: argument preparation immediately before
the same call fell from 15 to 6 instructions and 9 to 1 frame accesses.
The six-register helper itself was not replaced. C++ was still 2.95×
faster with inlining and 2.61× faster even with the call kept.

The exact-width/negative-value/duplicate-local/nested/aggregate/seven-arg
checks passed. The fallback-only binary was byte identical in both
compiler configurations. The improvement is a source-codegen experiment,
not a new general synthesis feature or a validated ordinary CLI build.
