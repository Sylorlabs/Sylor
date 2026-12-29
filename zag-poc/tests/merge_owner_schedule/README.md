# Carry buffer ownership across merge passes

The pinned `programs/sort_bench.syl` merges each adjacent run to scratch,
then immediately copies it back to the original array. The experiment
extracts those actual function bodies as the Sylor baseline. Its alternate
whole-caller schedule merges one complete pass from the current owner into
the other buffer and exchanges their roles once. An unpaired final run
must still be copied to the new owner. The caller consumes the returned
owner, avoiding a final copy merely to recover a fixed pointer.

At pass entry the owner contains the same successive sorted runs as the
baseline. Each pair uses the original left-first comparison order and
drains its remaining items without further comparisons. Disjoint output
windows neither touch other pairs nor feed a later input during the pass.
By induction the next pass sees exactly the same runs and comparison count.
The comparison tally is an observable result in the baseline and is not
removed. The new schedule changes buffer identity and scratch contents:
it requires two disjoint initialized-as-needed private buffers, an
independent counter, no observation of intermediate writes or scratch,
and replacement of every live consumer of the original pointer's contents
before teardown. An alias, fixed destination contract or concurrently
observable write disqualifies this owner-returning version. It is not an
implementation of the existing public pointer behavior and is not a
compiler transform.

The verifier uses signed int32 inputs held in eight-byte slots, the same
layout in Sylor, optimized C17 and optimized C++20. For each of the six
plan/backend combinations, it compares every returned value and the
comparison counter against a separate Python run-pair oracle. Negative
values, duplicates, empty/tiny arrays, unpaired tails, ordered/reversed
inputs, and threshold-sized holdouts are covered. Store counts are logical
pass output stores, excluding the shared input/output harness and counter.
At 262,144 elements this removes 4,718,592 of 9,437,184 logical stores. For
two to four elements behavior remains exact; on some unpaired sizes the
last-run copy recovers less than half the stores. A logical store is not
a machine instruction, cache transaction, or measured speedup. No timing,
compiler default, or claim of beating equally transformed C/C++.

On Linux x86-64 run:
```sh
python3 -B verify.py /path/to/pinned/zag-poc "$(mktemp -d)"
```
