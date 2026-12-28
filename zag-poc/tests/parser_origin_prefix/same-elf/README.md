# Same-image origin prefix attribution control

This is a causal control for the first separate-image run's empty-case
falsifier, not a new optimizer or a promotion candidate. Both paths
execute the **same pristine sectionless ELF** at the same code addresses,
with the same `argv[0]`, argument count, input path, and matched four-byte
`base` / `memo` strings. The argv parser writes one root translation
unit experiment scalar once. Each Parser object has the same layout and
performs the same eager module-prefix setup in both paths. Each actual mark
performs one original `node_code` evaluation, then the shared mode condition
selects the full legacy module+suffix work or the saved-prefix suffix.
No production API change, tag-only emitter, counters, or tracing is part
of the timed image. The retained branch and **common** initialization mean this
estimates marginal repeated work, not the total cost of enabling the
unconditional production candidate.

A separate diagnostic image has the identical dispatch shape plus real
legacy/suffix counters. It replays all seven exact ordered original traces,
checks independently validated direct/clone counts and mode admission
counters, and checks the pristine stdout before warming/timing. An
unrecognized equal-length flag fails instead of selecting silently.
CPU7 benchmarks new processes, not cold disk caches. Both modes use
the same preflight-pinned runtime source and fixture paths.

```sh
python3 prepare_toggle.py "$PREFIX_WORK/candidate" "$TOGGLE_WORK"
python3 emit_toggle.py "$PIN" "$STOCK_FOCUSED_DRIVER" "$TOGGLE_WORK" --cpu 2
python3 toggle_measure.py "$PIN" "$ORACLE" "$PREFIX_WORK/candidate/fixtures" \
  "$PREFIX_WORK/provenance-verified" "$TOGGLE_WORK" "$TOGGLE_WORK/evidence" \
  --cpu 7 --pairs 16 --batch 12 --seed 1933
```

Focused exact image emission is not compile speed. C++ is not timed here:
these are two executions of the same actual Sylor parser frontend for
attribution, separate from user-runtime competition.

## Same-ELF result

CPU7; 1,280 fresh-process measurements, 16 balanced pairs per case.
All seven mode-counter pairs matched the direct-record counts and all
70,932 ordered original provenance rows (four clones). No unrelated
backend work was changed between timed modes; the same pristine ELF ran
both. The bootstrap bound is descriptive, not a guarantee of causal
confidence with persistent order/system effects.

| Input | Base median ms | Memo median ms | Paired ratio | Upper 95% | Wins |
| --- | ---: | ---: | ---: | ---: | ---: |
| Parser test | 388.781 | 380.926 | 0.964 | 1.032 | 10/16 |
| ARM encoder | 130.371 | 124.600 | 0.942 | 0.980 | 14/16 |
| x86 backend | 129.112 | 124.335 | 0.971 | 0.985 | 12/16 |
| ARM optimizer | 101.513 | 97.565 | 0.950 | 0.991 | 11/16 |
| Qualified | 2.151 | 2.027 | 0.929 | 1.054 | 10/16 |
| Empty | 0.608 | 0.526 | 0.835 | 0.981 | 11/16 |
| Variant/embed | 0.966 | 0.955 | 1.011 | 1.053 | 6/16 |

No marks execute in the empty control in either mode; the trace counters
are both zero and both timed paths use common prefix setup. Its
-0.095 ms paired wall delta cannot be attributed to origin-prefix reuse;
the empty CPU bound crosses parity (1.039×). The qualified paired wall
delta is -0.173 ms; variant/embed is +0.010 ms. Effects on x86 and optimizer
are markedly order-sensitive: their base-first vs memo-first median
paired wall ratios are 0.993 vs 0.898 and 0.985 vs 0.844 respectively.
See `order-strata.json` for all cases and CPU/wall. Wall and CPU statistics
must not be conflated; optimizer CPU bound is 1.001× even with a 0.991× wall
bound.

These results support at most modest, workload-dependent overhead
reduction in a scoped frontend. They do not substantiate attributing the
first around-20% separate-image deltas to this one source change. The
5% protected noninferiority floor is not certified: qualified and
variant/embed wall bounds exceed 1.05. Keep defaults unchanged.
