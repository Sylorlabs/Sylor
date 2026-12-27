# Whole-buffer Zag-emitted packed prefix

`packed_pixel_probe.zag` uses Zag's x86 encoder to emit both loops for
the exact ordered RGB prefix: the outer 16-pixel block loop and the
inner effect recurrence. There are no C++ helper calls in either loop.
The two generated bodies mask after each round or defer masks to byte
pack. Both preserve old-channel reads and the output order; alpha is
copied exactly. A baseline-ISA C++ test harness selects the generated
body via a usable AVX2 check, only when at least 16 pixels exist and
the held-out observer is off. Held inputs, forced fallback, and scalar
tails use the original C++ scalar reference. The stand-in that writes a
wrong byte proves the selected path actually calls the blob, and that
those fallback branches bypass it. This does not simulate real
unsupported hardware. The executable is a test harness, not the ordinary
Zag CLI choosing a packed implementation.

Reproduce with `taskset -c 1 ./run_whole_packed.sh SEED SCALAR_ZAG NEW_DIR`.
Use the focused compiler described in README.md for SCALAR_ZAG; no
hand-edits to that source are needed. The script intentionally refuses
to run the strict C++ x86-64-v3 comparison on a machine that lacks
that level. The previous native primitive check remains available at
`../packed_byte_emit/run.sh`.

The independent oracle tests all output bytes including alpha across
312 cases per executable, including 0 through 33 pixels, full-key
tests, zero through 64 rounds, the held effect, and malformed input
refusal. It verifies all 273 timed outputs. The timed workload is
12 ordered stages with the external held effect **off**. File I/O,
startup and output allocation count. The C++ packed controls are
limited to x86-64-v3, unlike the historical host-native build.

| Pixels | Scalar Zag | Forced scalar, same harness | Zag packed | Strict packed C++ |
| ---: | ---: | ---: | ---: | ---: |
| 16,391 | 2.69 ms | 2.69 ms | 2.34 ms | 1.95 ms |
| 262,147 | 25.73 ms | 10.14 ms | 4.28 ms | 4.01 ms |
| 1,048,579 | 96.71 ms | 34.27 ms | 12.34 ms | 12.70 ms |

Pinned CPU 1, 13 shuffled rounds. The primary A/B holds the harness
fixed: on the million-pixel case, generated packed Zag beat its forced
scalar mode in all 13 pairs (2.80× median paired). Against matching
C++ packed code, a practically near-even 1.035× paired advantage for
Zag (8/13 wins) at that size does not prove a reliable win. Matching
C++ was ahead on the medium case (8/13, 0.809× Zag paired speedup).
Both matched deferred-mask builds were also close at the largest size
(13.23 ms Zag, 12.50 ms C++), not a default policy improvement.
Ordinary Zag uses a separate file/allocator path; its time is context,
not a direct compiler replay-versus-packed A/B.

Next require exact typed source matching (binding identity, verified
helper bodies, simultaneous update, invariant bounds and disjoint
storage) and actual runtime capability dispatch in a Zag executable
before claiming ordinary-source automatic selection. The probe's literal
constants are appropriate only for the one exact contract.
