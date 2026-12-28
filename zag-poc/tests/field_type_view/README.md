# Native field declaration view

**Research only.** Candidate changes the focused x86 AST route on
`b287e04fe118595f577f877fae29f70bb87a8133`, not the installed CLI or
default compiler. No full bootstrap or generated-program speed claim.

## Hypothesis

The earlier per-site memo avoided work only after a repeat, and failed
protected cases. Instead, compute the same answer on the first query without
allocating two dummy lists or copying a whole StructDecl into a scratch
descriptor. Search declarations in the existing order, then borrow the
first matching field's type and normalize it in exactly the old way.
The first exact struct wins even when it does not have the requested
member. No cached facts, deduplicated declarations, or cross-phase authority.
The borrowed type bytes have the same lifetime as the old shallow copy.
The backend still does both base-type evaluations and all original
dereference, optional, enum, ABI and offset logic. Nothing changes in the
direct ZIR path. This does not imply all machine-level union copies vanish.

## Measurement

Run the two arms from one seed-built focused compiler binary, same x86 input
and output path, randomized balanced pair orders, pinned CPU. The harness
requires each route and ELF SHA from the unmodified focused driver (SHA
`ce7fe6f1d1097fb9a0763c5cad91db2460dae6e7b528b1a92ab396375e7c17ca`)
and executes independent native checks for every case before timing and once
per timing block. It verifies every timed ELF. Large phases use single-process
pairs; small cases use grouped processes. Prespecify strict no above-baseline
observed wall upper bound per protected case; descriptive bootstrap bounds
are not a release guarantee. Use same-stock A/A with mode ignored as a noise
control. Report CPU and wall separately. Count in a separate run with
instrumentation on; never estimate cycles from removed work counts.

The corpus includes ARM encoder and optimizer *as source workloads compiled
for x86*, the parser, generic aggregate returns with an i64 and a slice,
signed C layout offsets and adjacent stores, bool normalization, declaration
winner, pointer and lexical restore checks. The scalar `no-field` control
must use the direct ZIR path and count zero ordinary lookups.

## Reproduce

From the research checkout, let `R` be the pristine pinned `zag-poc`
directory, `T` this package and `W` a new scratch directory outside both
checkouts. Absolute paths below avoid compiler output relative to its cwd.

```sh
mkdir "$W"
python3 "$T/prepare.py" "$R" "$W/snapshot" \
  "$T/../compiler_workload_probe/sylor_source_route.syl" \
  "$T/../field_type_memo/view/resolve.syl" > "$W/source-pins.txt"
diff "$T/source-pins.txt" "$W/source-pins.txt"
(cd "$W/snapshot" && timeout 420 taskset -c 2 "$R/znc" \
  selfhost/native/research_field_view.syl -o "$W/field-view-driver" \
  --no-zagd --no-analyze --no-foreground-cache)
python3 -B "$T/measure.py" "$W/field-view-driver" --root "$R" \
  --out "$W/paired" --cpu 4 --pairs 6 --small-pairs 10 --small-batch 10
python3 -B "$T/count.py" "$W/field-view-driver" "$R" "$W/counts"
```

The seed here is the checked-in x86 compiler, SHA
`498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef`.
Its seed-build switches do not disable the focused driver's runtime
effect and verified-IR checks. Use independent ordinary stock-driver
runs to check preserved effect rejections as well as correct output.

Optional parser/expansion-only native proof: after generating the snapshot,
extract the old resolver and the exact same candidate from it, then compile
and run the comparator:

```sh
python3 "$T/prepare_isolated.py" "$R" "$W/snapshot" \
  "$W/snapshot/selfhost/native/view_probe.syl"
(cd "$W/snapshot" && timeout 100 "$R/znc" selfhost/native/view_probe.syl \
  -o "$W/view-probe" --no-zagd --no-analyze --no-foreground-cache)
"$W/view-probe"; result=$?; test "$result" = 42
```

The isolated probe tests duplicate raw struct names, first duplicate member,
kind and case distinctions, type normalization, declaration-list replacement,
middle and late field pointers, and a collision with a name emitted by the
actual generic expander. It explicitly verifies the latter struct exists, with
a field the first lacks. This is an internal resolver invariant, not a claim
that a normal typed source program can intentionally define both names.

## Native check: allocations versus union snapshots

Run `native_alloc_path.py` with the stock focused-driver ELF. It discovers
the sectionless legacy branch and follows both real cap-one calls to the
allocator; they request 72 and 16 bytes. That gives two calls and 88 requested
bytes per counted legacy branch. These are not calls to mmap and not a claim
about RSS.

Build the independent relocation oracle for the machine views:
```sh
python3 "$T/prepare_machine_oracle.py" "$R" "$W/snapshot" \
  "$T/../field_type_memo/view/fixture.syl"
(cd "$W/snapshot" && timeout 100 "$R/znc" \
  selfhost/native/research_field_view_diagnostic.syl -o "$W/machine-oracle" \
  --no-zagd --no-analyze --no-foreground-cache)
python3 "$T/view_copy_disasm.py" "$W/machine-oracle" \
   --full "$W/field-view-driver"
```

The full driver's view helper contains no legacy constructor calls. Its five
direct calls are two length helpers, two string comparisons, and unchanged
normalization. It still makes 29 inline qword loads/stores for the Node
value on every declaration visited before the tag branch. Verified against
the full candidate machine code, not inferred from the candidate source.
The next experiment should remove this unnecessary copy, not tune the
small cache. See [snapshot candidate and controls](next/README.md).

## Results: allocation win, no compiler-speed claim

The focus driver built in 192.947 seconds and retained the ordinary
source inputs. The main comparison ran on Xeon Platinum 8573C, CPU 4,
14:38:45–14:42:24 UTC, after the A/A and pilot had ended. The pilot
overlapped A/A on CPU 4 at the beginning; its data are retained but are
not used to claim a timing win. A/A passed the same verified stock ELF
as both modes via a shell adapter (its manifest driver hash names the
adapter); identical no-field endpoints still exhibited timing noise.

Clean pairs: median of view/base ratios, not ratio of arm medians.
Lower is better. Upper is the descriptive stratified 95% wall bound.

| Input | Ordinary queries | Legacy allocator calls bypassed | Wall ratio | CPU ratio | Wall upper | Median peak RSS base → view (KiB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Compiler parser test | 8,803 | 17,606 | 1.0058 | 1.0059 | 1.0110 | 185,764 → 184,388 |
| AArch64 encoder test | 920 | 1,840 | 0.9814 | 0.9850 | 1.0224 | 59,376 → 59,232 |
| AArch64 optimizer holdout | 336 | 672 | 0.9774 | 0.9814 | 1.0244 | 48,320 → 48,270 |
| Direct ZIR no-field control | 0 | 0 | 1.0421 | 1.0336 | 1.1085 | 18,560 → 18,560 |

All six parser pairs reduced peak RSS, by about 1.34 MiB at the median.
The 17,606 avoided calls account for 774,664 bytes requested at those
specific old initializers (call count inferred from verified machine code
and branch counts, not system tracing). The timings do **not** clear the
protected floor. Even the encoder and optimizer's favorable point estimates
have upper bounds above baseline. Tiny samples are especially noisy.
Leave default unchanged. Byte-identical ELFs mean there is no change to
the tested generated runtime, and this is not a C++ competitiveness result.

The clean A/B verified 1,836 timed ELFs and 42 preflight ELFs, and rejected
two effect-violating programs in both arms with the exact original
diagnostic and no output file. Separately, count mode verified all 21
cases against stock ELFs; independent CPU 3 smoke verified 25 stock/base/
view count-off/on builds across five cases. The isolated native proof and
two deliberate broken variants verified snapshot-independent field
selection semantics (the wrong winner returned exit 4, and wrong member
index returned exit 3). Raw data and run parameters are in
[`results/`](results/).
