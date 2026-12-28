# Same stencil cells, fewer addresses rebuilt

The Jacobi kernel still updates every interior cell in the same order,
using identical IEEE-754 operations (no contraction or reassociation).
No cone, algorithm switching, skipped cells, or different checksum.
Only the kernel's induction representation changes:

1. Original i32 row/index expressions.
2. Same indexed expressions using i64 induction/address arithmetic.
   This control removes tight i32 conversions without changing addresses.
3. Row starts prepared once, then four byte cursors (current, above,
   below, destination) advance by eight. Neighbor offsets are ±8.
   No per-cell multiply to reconstruct an address.

Optimized C++ gets both the original indexed and the same cursor form
and retains the justified disjoint ping-pong pointers. The Sylor
variants use the pinned focused current-source driver from
[the route experiment](SYLOR-SOURCE-ROUTES.md). Each took the verified
AST bridge. This is a source diagnostic, not an automatic lowering,
a rebuilt standard CLI, or a change enabled on any branch. The raw
address casts are confined to this pinned standalone source and its
existing input bounds; a compiler implementation must prove the
validity of stepping, disjoint lifetimes, and absence of intervening
effects on pointer bases. Keep pointer provenance in the compiler
representation rather than requiring the source casts used here.

## Results

One Xeon Platinum 8573C CPU (CPU 1), 25 paired blocks with each
mode appearing five times in each position, GCC 14.2 as usual
(`-O3 -march=native -ffp-contract=off -std=c++20`). Timed process startup,
initialization, full sweep phase, checksum and output. Five native
forms matched an independent Python replay byte for byte across 80
full grids (400 comparisons), including narrow and odd dimensions,
odd/even sweep parity and nonzero seeded interiors. All timed
checksum lines matched byte for byte.

| Shape | Indexed Sylor median | Cursor Sylor median | Wide-indexed Sylor gain | Cursor Sylor gain | C++ cursor / indexed speedup | C++ lead with cursors |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 8×9×5 | 1.473 ms | 1.469 ms | 0.990× | 1.005× | 1.134× | startup dominated |
| 256×256×200 | 311.515 ms | 155.966 ms | 1.306× | 2.033× | 0.906× | 7.985× |
| 263×257×257 | 497.762 ms | 236.904 ms | 1.336× | 2.048× | 1.196× | 9.663× |
| 679×511×31, seeded | 343.822 ms | 175.552 ms | 1.330× | 1.956× | 1.081× | 5.315× |

Reported ratios use medians of individual paired ratios, not the ratio
of column medians. The tiny case is neither a meaningful kernel-speed
comparison nor proof against a protected regression.

From the successful inner backedge of the source-built ELF (objdump
with raw bytes suppressed), static instructions per visited cell:

| Sylor form | Instructions | Address imul | Push/pop | Explicit rbp frame accesses |
| --- | ---: | ---: | ---: | ---: |
| Indexed i32 | 185 | 6 | 24 | 20 |
| Indexed i64 | 138 | 6 | 26 | 20 |
| Cursor | 87 | 0 | 14 | 20 |

Each still performs four scalar adds and two scalar multiplies. These
are static selected instructions, not measured retired instructions or
individual latency attribution. The next question is register residency:
the cursor variant still uses 20 frame accesses per cell. The appropriate
compiler test is to preserve affine addresses across the actual loop
backedge, then keep that recurring state in registers. Demonstrate it on
unchanged source, with orthogonal bounds/alias/escape controls, before
considering promotion. No more speedup can be claimed from a source
diagnostic alone.

## Reproduction

Use the pinned stencil pair in the parent of
[the seed scorecard](SYLOR-RUNTIME.md). Run
`sylor_row_cursor.py STENCIL_SYL STENCIL_CPP OUT`, then use the
focused source driver for each generated `*.syl`, naming the output
by replacing `.syl` with `-sylor`. Compile each generated `*.cpp`
with the flags above, replacing `.cpp` with `-cpp`.
Run `sylor_row_cursor_trial.py OUT --cpu 1 --csv RUN.csv`.
[Raw pairs](sylor-row-cursor-paired.csv) are included.
