# A compiler workload for Performance → Efficiency

The inputs are two focused Zag source-to-ELF drivers built from the
word-leaf and inline-word versions of the backend (see
../direct_call_probe/INLINE-WORD.md). They each compile the exact same
`selfhost/native/packed_helper_probe.zag`. This is compiler code that
imports the real parser and machine encoder, not an application toy.
Each produced executable must in turn parse a scalar Zag helper and
emit the same packed machine bytes. The output binaries from the two
drivers need not be byte-identical; the emitted bytes of the tested
helper must match.

Run from `zag-poc`:
`taskset -c CPU python3 tests/compiler_workload_probe/run.py BEFORE AFTER NEW_DIR`.
Each pair alternates order. Wall, user/system CPU time, peak RSS, ELF
size, and output hash are recorded separately. A per-run timeout
prevents a stalled investigation from silently continuing. The
successful packed-helper output is a smoke check, not a compiler
correctness proof.

Treat this as a targeted codegen self-application experiment, not
a full stage-1/2/3 bootstrap or a completed superoptimizer. First,
test a proposed transformation on protected performance scenarios and
keep a baseline for each. Only then compare efficiency (e.g. executable
size or compiler peak memory) without allowing a drop on any locked
performance scenario. Inconclusive data does not release the baseline.
Promotion requires additional independent compiler workloads, the
official clean self-host stages, semantic checks, and fixed point.

## First paired result

Pinned CPU 1, three alternating pairs: the focused baseline median
was 10.70 s; the candidate median was 11.51 s (7.62% higher, and
slower on all three pairs). Peak RSS was 114,236 vs 114,452 KiB by
median. All six compiler executables were byte-identical
(`79029bc64a707104441fab33637305d03079962cb1e8f8d25b951f3d97c022ee`);
all produced exactly the same smoke-test packed bytes. Therefore this
candidate added build cost and produced no executable improvement for
this target. That does not invalidate its application-side benefit.
Keep the compiler's baseline for this scenario. A concrete lead is
avoiding allocation/analysis for clearly ineligible inline candidates;
the timing alone does not prove which internal step caused the cost.

Once a verified full CLI is available, emit two compilers from the same
pinned inputs with default Freedom vs. `--no-freedom`, keeping caches
and other flags identical. Separately measure (1) the cost of generating
each compiler, and (2) each generated compiler running the same held-out
compile jobs. The report and inspect flags can force retained ZIR and
alter route selection; use separate untimed diagnostic runs, not those
flags in the normal performance samples. This focused test is an
inline-codegen on/off A/B, not that whole-Freedom ablation.
