# Native runtime scorecard after the Sylor rename

Pinned `main` at `b287e04fe118595f577f877fae29f70bb87a8133`, tested
from a detached checkout. Its committed `znc 2026.07.0-dev` (edition
2026) is **the same seed binary** as this research branch, SHA-256
`498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef`.
This measures the currently checked-in command against workload
oracles, **not** a newly rebuilt Sylor compiler or any Freedom effect.
The earlier self-compiler speed tests measured build time, not these
executable runtimes. No changes to main or the filename migration.

From main's `zag-poc/`, build `benchmarks/cases/loop_chain.syl` as
`loop-checked` with `./znc INPUT -o OUTPUT --cpu native --no-zagd
--no-foreground-cache`. Keep analysis enabled. Use the same command
with the historical standalone stencil and ray inputs from the parent of
this research commit, copied unchanged except for their file suffix
to `stencil.syl` and `ray.syl` in a scratch directory. Do not copy
these older workload sources back to main. Build output names
`stencil-checked` and `ray-checked`. Analysis emitted output-string
lifetime warnings on the loop and ray; compiling with analysis
disabled produced byte-identical executable files for all three.

Build the independent loop reference from main's
`../benchmarks/reference/loop_chain.c` with GCC 14.2
`-O3 -march=native`; name it `loop-ref`. The other references are
`benchmarks/rattle-head-to-head/ref_cpp/stencil_2d_bench.cpp` and
`benchmarks/rattle-head-to-head/equivalent_workloads/ray_tracer/ray_tracer.cpp`
from the research parent; build as `stencil-ref` and `ray-ref` with
G++ 14.2 `-O3 -march=native -ffp-contract=off -std=c++20`. Then run
`sylor_runtime_scorecard.py BINARY_DIR --cpu 1 --csv FILE`.

CPU 1 on Xeon Platinum 8573C. Thirty pairs with randomized, balanced
order; optimized references and Sylor built separately and never
linked together. Runtime includes process launch and captured output,
not compilation. All 120 timed output pairs matched their expected
bytes and had no stderr. Both ray executables also passed all four
verification obligations and all four published golden frame counts.
Stencil checks cover the reported center and grid checksum, not a
byte comparison of every cell.

| Workload | Sylor median | Optimized reference median | Paired slowdown |
| --- | ---: | ---: | ---: |
| Scalar recurrence vs C | 529.945 ms | 89.864 ms | 6.15× |
| Q16.16 ray tracer, 32 frames vs C++ | 436.461 ms | 101.581 ms | 4.41× |
| Five-point stencil, 256×256×200 vs C++ | 242.985 ms | 14.437 ms | 16.66× |
| Stencil, 263×257×257 vs C++ | 317.411 ms | 19.084 ms | 17.34× |

See [raw times](sylor-runtime-paired.csv). Timings are for these exact
modes, not a broad performance claim.

## Why the gap persists

For the recurrence's native backedge, the seed emitted seven repeated
sequences that mask and sign-extend 32-bit values, plus stack traffic
for the counter and state. GCC keeps state and counter in registers,
using a six-instruction loop with a shift, LEA, mask and loop control.
The two source programs have the same recurrence and exact output;
these are code generation differences, not a different algorithm.
The seed's stencil uses scalar floating-point arithmetic. Optimized
C++ uses packed double operations, with disjoint source and destination
buffers; its reference expresses that contract using `__restrict`.

The next architectural question is whether Sylor can carry exact
integer width/range and buffer disjointness as checked facts into
lowering, so separate passes don't repeatedly recover them. This is a
hypothesis, not proof that it removes the measured gap.

Two separate 16-pair diagnostics held output constant:
- Widening only the recurrence's state and index to i64 shortened the
  Sylor executable from 554.354 to 158.554 ms medians (3.24× paired).
  The inputs stay in the documented signed-32-bit bounds. This is a
  source diagnostic, not an optimizer improvement or the standard
  workload. It changes more than just the seven sequences.
- With GCC's loop and SLP vectorizers disabled
  (`-fno-tree-loop-vectorize -fno-tree-slp-vectorize`), the optimized
  C++ square stencil still led 9.53× paired (25.666 vs 241.943 ms
  medians). No packed add/multiply remained in that reference's
  disassembly. SIMD is only part of the performance difference.

See [diagnostic raw times](sylor-runtime-controls.csv).
