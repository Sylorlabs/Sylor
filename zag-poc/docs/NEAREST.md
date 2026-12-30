# Exact nearest targets in two dimensions

`std:nearest` is an opt-in Sylor 2027 library. A game can ask for the nearest
three targets and use the same call whether it has ten enemies or ten thousand.
The caller owns the scene and chooses when to move targets. There are no
threads, graphics dependencies, or background updates.

```syl
@import("std:nearest") as near

fn main() i32 {
    let targets: near.Scene = near.scene(384);
    let status: i32 = targets.status;
    if (status == 0) {
        let drone: i32 = near.add(&targets,1042,80,-4);
        if (drone < 0) { status = drone; }
        else { status = near.move_to(&targets,drone,75,-4); }
    }
    if (status == 0) {
        let n: i32 = near.nearest(&targets,64,0,3);
        if (n < 0) { status = n; }
        if (n > 0) {
            let closest: near.Hit = near.hit(&targets,0);
            if (closest.id == 1042) { _zag_println("Locked"); }
        }
    }
    near.release(&targets);
    return status;
}
```

The [tower defense example](../examples/nearest/defense.syl) moves 384 drones
over 30 frames. Four towers each take three targets per frame.

## Contract

- Each `add` returns a stable zero-based insertion index. Use it with `move_to`.
  IDs are signed 64-bit game data. Positions and queries use signed 32-bit
  coordinates. Repeated IDs, positions and even identical records remain
  distinct targets. There is no removal or implicit self-exclusion.
- `nearest(&scene,x,y,k)` returns `min(k, scene.count)` on success. An empty
  scene and a request for zero hits both succeed. Results are ordered by
  squared Euclidean distance, then insertion index. To break distance ties
  by signed ID first, set `id_first`. The final tie-breaker is still the index.
- `hit(&scene,rank)` returns a copy containing `valid`, `index`, `id`, `x`, `y`,
  `high` and `low`. The last two give the exact squared distance
  `high * 2^62 + low`. Compare the two nonnegative limbs in that order.
  Invalid ranks give `valid=false`. A new query, including an invalid request
  for k, replaces the previous results. Successful adds, moves and rebuilds
  invalidate them. A previously copied hit retains its original values.
- Check `scene.status` after construction. A failed scene propagates that
  error on operations. Call `release` once even on construction failure.
  Treat scene fields as read-only diagnostics. The scene is a single-owner
  resource with shared result slots. Serialize access and avoid copying it.
- `reference` takes the same arguments as `nearest` and always scans all
  targets for nonempty requests. `prepare` eagerly builds or refits the grid
  and needs a nonempty scene with grid storage. It returns zero on success,
  as does `move_to`.

| Status | Meaning |
| --- | --- |
| `invalid()` = -1 | Invalid capacity or options, k outside 0 through max_hits, unknown movement index or unavailable grid for prepare |
| `over_budget()` = -2 | Storage requested by this strategy would exceed memory_bytes |
| `allocation_failed()` = -3 | Runtime allocator returned null for the requested storage |
| `full()` = -4 | All insertion slots are occupied |

The budget is checked before requesting storage. A runtime that terminates
on global out-of-memory can still terminate the process. The cap covers
requested scene payload, excluding allocator metadata, stack and caller data.

## Choosing a strategy

```syl
let opts: near.Options = near.options();
opts.strategy = near.Strategy.grid;
opts.max_hits = 8;
opts.id_first = true;
opts.memory_bytes = 524288;
let targets: near.Scene = near.configured(8192,opts);
```

The default options are `Strategy.automatic`, 32 result slots, a 64 MiB
ceiling, automatic grid sizing (`cells_per_axis=0`) and insertion-order ties.
Capacity can be 0 through 1,048,576. The hit limit can be 1 through 64.
A positive axis override from 1 through 128 bounds both grid dimensions.

* Automatic reserves index space if capacity is at least 128 and the budget
  allows. The first nonempty lookup scans unless the caller prepared the grid.
  Subsequent lookups use the grid when at least 128 targets are active and
  `8*k < count`. A one-cell grid falls back to a scan. Reference queries
  do not trigger the repeated-query heuristic.
* Linear reserves only point and result storage. It suits one-off queries
  and dense clusters where many candidates occupy a single cell.
* Grid requires index space and builds on the first nonempty query if needed.
  Call `prepare` once before timing a batch to separate setup from queries.
  Adds and moves maintain membership in constant time. If the active
  population grows substantially or spreads beyond the old bounds, call
  `prepare` again to redistribute it. Refitting affects cost only.

With capacity C and hit limit K the linear payload is `24*(C+K)` bytes.
A grid adds `16*C + 8*S²` bytes, where S defaults to the first power of two
with `6*S² >= C`, capped at 128. At setup time the same rule uses active count
to choose a potentially smaller grid within the reservation. One preallocated
buffer holds the points, sorted result slots, two links per indexed point and
cell heads. There are no per-move, rebuild or query allocations. Inspect
`reserved_bytes`, `used_grid`, `cells_visited` and `distance_tests` in a game
workload to choose a policy.

## Why stopping early is exact

1. On each axis, setup chooses width `1 + floor((max-min)/side)` and trims
   trailing empty cells. All internal boundaries are representable coordinates.
   An edge cell extends indefinitely on its exterior side. Movement beyond
   the original bounds still assigns each point to exactly one cell. Doubly
   linked lists let a crossing unlink and relink a point without rebuilding.
2. Search starts in the query's cell. Each expansion visits new columns,
   then new rows including their corners. It maintains a rectangle of
   complete cells with no repeats. After each examined point a sorted
   insertion keeps the first k records seen so far under the full tie order.
3. Consider the rectangle along x. If its inclusive lower edge L has a
   neighboring cell, any target to its left is at least `qx-L+1` units away.
   If its exclusive upper edge U has a neighbor, the right gap is `U-qx`.
   Use both axes and ignore sides without neighbors. Every unseen target
   crosses at least one such side. Its squared distance is at least the square
   of the smallest gap. Stop only when k results exist and this bound is
   **strictly greater** than the kth distance, or all points were tested.
   Equality must continue because a better tie-breaker may be just outside.
4. Deltas are widened before subtraction and their magnitudes never exceed
   `2^32-1`. If both are below `2^31`, the sum of squares fits signed i64.
   Otherwise square each large magnitude as `(2^31+t)² = 2^62 + 2^32*t + t²`.
   Split the cross term at bit 62 before adding. Both low terms are below
   `2^62`, so their sum and the later sum of the two low limbs fit signed
   i64. Carry at bit 62 each time. The maximum squared distance needs 65 bits.

Setup costs O(N + B) for N active points and B cells. A query visiting V cells
and D points costs O(V + D*k). In a sparse or skewed scene this can reach
O(B + N*k). The index does not guarantee faster queries on every distribution.

## Replaying the checks

From `zag-poc`, point ZNC at a native edition-2027 Archimedes executable.

```sh
ZNC=/path/to/archimedes bash tests/run_archimedes_nearest.sh
ZNC=/path/to/archimedes NEAREST_TIMING=1 ZAG_TEST_KEEP_WORK=1 bash tests/run_archimedes_nearest.sh
```

The runner builds each client with strict analysis including imports, in
ordinary, checked and memory-sanitized modes. It checks allocation counters,
a tie across a cell edge, exact memory cutoffs, invalidation, refits, the
example and a small paired workload. The [independent verifier](../tests/nearest/oracle.syl)
tests 420 ordered queries per build, including both tie policies, all-coincident
and collinear inputs, signed extremes, duplicate IDs and six frames of
movement. It recomputes distances using base-65536 arithmetic, verifies each
hit against regenerated inputs and proves rank by counting all targets that
precede the last hit. Exactly k distinct sorted hits ending at rank k-1
must be the first k. It also counts the points inside the visited rectangle
and checks that every skipped point was strictly farther than the last hit.

## Measured workload

Local Apple M5, macOS arm64, Archimedes 2027.0.0-dev core17, ordinary builds.
Each [benchmark](../tests/nearest/bench.syl) process measures 128 fresh scene
constructions, fills and releases including grid setup when selected. A
separately prepared scene of 8,192 points serves 64 frames with 32 moves and
128 five-hit queries per frame. Work timing includes those moves, all 8,192
queries, hit reads and the result checksum. It excludes process startup, setup
and printing. The monotonic timer reports whole milliseconds. The runner
alternates which implementation runs first. Checksums matched on all pairs.
The exhaustive verifier above is separate from this checksum comparison.

| Seed | Scan setup ×128 ms | Grid setup ×128 ms | Scan work ms | Grid work ms | Grid distance tests | Grid cell visits |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 487 | 17 | 79 | 2050 | 18 | 169683 | 85400 |
| 5903 | 18 | 71 | 1681 | 13 | 170620 | 85590 |
| 17941 | 18 | 70 | 1807 | 13 | 171082 | 85909 |
| 30013 | 19 | 65 | 1817 | 13 | 167129 | 83863 |
| 65063 | 18 | 76 | 2460 | 20 | 169187 | 85101 |

Median setup per scene was about 0.14 ms for the scan and 0.55 ms for the
grid. The grid used 361,216 bytes against 197,376 for the scan. Median work
time was 13 ms with the grid and 1,817 ms with the scan. The grid tested a
median 169,683 distances against 67,108,864 on every scan run. These are
synthetic, well-distributed scenes with heavy index reuse. Neither the timing
nor the break-even point is a general guarantee for games.
