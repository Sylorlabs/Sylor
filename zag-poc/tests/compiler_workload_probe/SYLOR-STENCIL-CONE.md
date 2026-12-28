# Skip work outside a stencil's dependency cone

This experiment tests an algorithm change, separate from better code
generation or vectorization. The original Jacobi update uses a five-point
neighborhood, fixed boundaries and two initially +0.0 interior buffers.
For sweep t (one-based), a cell farther than t from every boundary
cannot have received a nonzero contribution. By induction all inputs at
the preceding sweep are +0.0, so the fixed ordered stencil evaluates to
+0.0 there and the untouched ping-pong destination already contains it.
If a cell could have been visited at an earlier sweep, its distance
would already be no greater than t, so stale skipped values cannot
occur. Keep the existing evaluation order inside each updated span.

The generated plan evaluates one full span on top/bottom rows or where
strips meet, and two nonoverlapping side spans elsewhere. The generator
accepts only the exact pinned standalone source definitions, not
arbitrary Sylor programs. A seeded interior variant uses original
replay for both languages. Broader compiler admission must independently
verify fixed radius/boundaries, the initializer's exact floating-point
zero, disjoint ping-pong allocation, identical operations (no FMA or
reassociation), and absence of intermediate observers or unexpected
effects. An unfamiliar input is not permission to assume these facts.

## Results

Current committed Sylor edition-2026 seed from main b287e04 (analyzer on,
native CPU, daemon and foreground cache off) and G++ 14.2
`-O3 -march=native -ffp-contract=off -std=c++20`. Paired balanced
permutations across all four binaries, 24 per scenario on CPU 2 of Xeon
Platinum 8573C; current-source witness compilation ran on another core
during part of the experiment. Timing from process launch to captured
result includes both allocations, initialization, loop, result checksum
and output. C++ gets exactly the same algorithm, guard, and arithmetic
order. Values are medians of per-pair speedup ratios.

| Grid × sweeps | Cells skipped | Sylor plan vs replay | C++ plan vs replay | Optimized C++ lead with same plan |
| --- | ---: | ---: | ---: | ---: |
| 256×256×200 | 20.92% | 1.307× | 1.127× | 13.580× |
| 1024×1024×16 | 96.71% | 7.462× | 1.921× | 2.345× |
| 679×511×31 | 89.38% | 6.275× | 1.994× | 3.221× |
| 679×511×31, seeded | none (fallback) | 1.005× | 0.995× | 10.000× |

The skipped counts are exact from summing
`max(nx-2-2t,0)*max(ny-2-2t,0)`. Both languages' two native programs
matched the independent scalar Python oracle bit-for-bit on every cell
of 100 cases (400 full-grid comparisons), including both parities,
boundary meeting, narrow/awkward grids and nonzero seeded interiors.
For a seeded 15×17 grid, forcing the cone instead of the replay fallback
produced different native bytes; a changed source identity was refused
before generating files. Every timed result's reports matched byte for
byte. The three additional full grids from the focused current-source
backend matched both plans and C++.

The local-dependency plan saves real work; it is not a general speed
claim and does not close the same-plan backend gap. A default policy
still needs protected long, tiny and dense/seeded cases, not just this
favorable short-sweep regime. Seeded parity is descriptive, not proof
of the strict no-loss floor. No compiler change or default promotion.

## Reproduction

Use the pinned old standalone stencil pair documented in
[the separate scorecard](SYLOR-RUNTIME.md).
Run `sylor_stencil_cone.py STENCIL_SYL STENCIL_CPP OUT`.
Build each generated `{replay,cone}-{perf,grid}.syl` and
`{replay,cone}-{perf,grid}.cpp` independently with the flags above,
appending `-sylor` or `-cpp` to the binary basename.
Run `sylor_stencil_cone_trial.py OUT --cpu 2 --csv RESULTS`.
See [paired raw timings](sylor-stencil-cone-paired.csv).
