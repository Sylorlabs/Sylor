# Deferred byte masks vs per-round masks

The RGB prefix has only add/subtract/multiply on carried state.
Projection modulo 256 commutes with those operations and with wrapping
modulo 65536. This lets the words carry all their low 16 bits until the
end of the prefix. Normalize before the held-out clamp, comparison and
division. `python3 mask_observer.py` gives a counterexample to moving
normalization past that kind of observer. Full source recognition must
also exclude effects, traps, and other observations of intermediate bits.

Build both packed C++ controls with
`g++ -O3 -march=x86-64-v3 -static -Wall -Wextra -Werror -DPACKED pixels.cpp`,
adding `-DDEFER_LOW_BYTE` to the second. The historical packed control
used AVX2 intrinsics but `-march=native` allowed the host compiler to
emit EVEX `vpandq`. Use the explicit v3 target for a strict AVX2
comparison. This does not change the historical observations. It
distinguishes the CPU target of the new controlled experiment.

Add the deferred executable as the last optional argument to the
`run.py` command in SUMMARY.md. Both controls passed 312 whole-buffer
oracle cases, including full-key sweeps with a held-out stage. All
273 outputs across seven timed executables matched. Inspection of
`main` on the v3 builds found three `vpand` inside the packed recurrence
on the original control and zero on the deferred control; the deferred
build had all three just after the backedge instead.

| Pixels | Per-round mask | Deferred mask | Paired speedup | Deferred wins |
| ---: | ---: | ---: | ---: | ---: |
| 16,391 | 1.96 ms | 1.96 ms | 0.99× | 5/13 |
| 262,147 | 3.39 ms | 3.17 ms | 1.06× | 8/13 |
| 1,048,579 | 6.74 ms | 6.30 ms | 1.02× | 8/13 |

These medians include startup, allocation and ordered file I/O; the
small/noisy difference does not justify changing default policy. The
important result is that an exact transformation removed work from
an actual vector loop without weakening the observer semantics. This
is a C++ control for later Zag codegen, not automatic Zag selection.
