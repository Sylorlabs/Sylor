# Does native emission already know its frame size?

On Linux x86-64, native lowering first estimates its stack frame with a
separate AST walk, emits a prologue, and patches its immediate after lowering
the body and cleanups. Today it reserves the larger of the scan estimate and
the aligned emission slot high-water mark. This diagnostic leaves that rule
unchanged and measures which input determines the answer.

Apply `frame-shadow.patch` from repository root with
`git apply --unidiff-zero`. Build the existing focused driver
`selfhost/native/peephole_source_probe.zag` before and after applying it with
the pinned checked-in seed and `--no-analyze --no-foreground-cache --no-zagd`.
Run `python3 tests/compiler_workload_probe/frame_shadow.py BASE SHADOW
--cpu 1 --repeats 2 --csv frame-shadow-per-function.csv` from the project
directory. Baseline and diagnostic driver SHA-256 are respectively
`90016f3fb8c636f064d3ab40ca4d97b55c095bd6df9093b4f37165026ef1d0b0` and
`a0beecb837f2f5d6476c68364db0f99c8944529f975ae52043a73b119ade6927`.

## Result

| Compiler workload | Non-leaf functions | Scan smaller | Equal | Scan larger | Scan time over two instrumented runs |
| --- | ---: | ---: | ---: | ---: | ---: |
| Parser / encoder | 997 | 426 | 358 | 213 | 3.43–3.52 s |
| Pixel backend | 1011 | 431 | 365 | 215 | 3.61–3.62 s |

About 79% of frame selections on each input were already fully determined by
emission. The remaining approximately 21% currently reserve more from the
scan; the maximum observed difference is 4240 bytes in `resolve_src`
(22352 vs 18112), followed by 3728 bytes in `qualify_decl` (6240 vs 2512).
The eight executable fixtures also include scan-larger cases: 304 bytes
in the x86 by-value aggregate fixture and 160 in the defer fixture. Treat
these as witnesses, not proof that the excess is necessary or removable.

Every output ELF was byte-identical to the uninstrumented driver. All eight
regression binaries returned the expected exit status and stdout. Timing
covers the scan's preparation, walk, and teardown; clocks bound that interval,
and per-function diagnostic output is outside it. These Xeon 8573C CPU 1
samples are descriptive, not a measured speedup or full CLI bootstrap.
The raw records include both wall times, aligned sizes, and every function
label/name/line; labels distinguish same-named rows.

Next experiment: build a conservative evidence path from lowering's actual
frame-slot reservations and access extents, including aggregate address
escapes, incoming argument slots, alignment, and deferred cleanups. Use a
deliberately undersized reservation as a negative control. Keep the scan as
a fallback where the checker cannot establish coverage and preserve the
frame instruction shape expected by register allocation. Do not use the
observed 79% as an eligibility test: the point is to establish that evidence
without first doing the scan.
