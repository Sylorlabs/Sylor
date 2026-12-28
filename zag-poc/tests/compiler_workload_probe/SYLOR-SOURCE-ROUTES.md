# Which native path actually runs?

Use the verified source-route driver in this directory with the
**renamed main source pinned at b287e04fe118595f577f877fae29f70bb87a8133**.
Copy `sylor_source_route.syl` to `selfhost/native/research_source_route.syl`
in an isolated checkout of main. Build it using the registered x86 seed
and `./znc selfhost/native/research_source_route.syl --no-zagd
--no-analyze --no-foreground-cache -o SOURCE_DRIVER`. Build completed
locally in 3m55s. Driver SHA-256:
`ce7fe6f1d1097fb9a0763c5cad91db2460dae6e7b528b1a92ab396375e7c17ca`.
Invoke `SOURCE_DRIVER INPUT.syl OUTPUT`. This focused driver constructs
origin/effect authority, checks capabilities, chooses the actual
direct-ZIR versus AST-bridge route, then runs the source tree's width,
vector-register, general allocation, optimizer, peephole and ELF writer.
It is **not** a standard CLI bootstrap, has no optional transforms, and
is not evidence of a full CLI fixed point.

| Source input | Measured path | Runtime gap vs same optimized C/C++ |
| --- | --- | ---: |
| Simple i32 called addition returning 42 | Direct ZIR, native exit 42 | not timed |
| Main's scalar recurrence | Verified AST bridge, `ast-subset` | 6.361× |
| Standalone ray, 32 frames | Verified AST bridge, `ast-subset` | 4.372× |
| Standalone square stencil | Verified AST bridge, `ast-subset` | 17.259× |
| Standalone awkward stencil | Verified AST bridge, `ast-subset` | 17.963× |

All baseline workload ELFs differ from the checked-in seed, but match
the independent output checks, including all ray goldens and 120 timed
paired checks. See [source-built timing pairs](sylor-source-runtime-paired.csv).
Used the same scorecard and standalone GCC/G++ references as
[the seed comparison](SYLOR-RUNTIME.md), CPU 1; another workload was
timed on CPU 2 during a portion of the session. Do not attribute
sub-percent differences to codegen based on these overlapping runs.

## What should change

A faster direct-ZIR pass does not reach these real programs today:
route eligibility is module-wide. A narrow checked kernel region could
be admitted independently rather than having an unrelated wrapper or
printing helper disqualify it. First implementation should refuse
uncertain escapes, exceptions, inconsistent numeric modes, and ambiguous
ABI or memory facts. Use replay as fallback and preserve explicit
negative tests. A scoped transfer of proved facts across the existing
AST bridge is another credible option, not yet compared here.

- **Scalar recurrence:** Preserve low bits once through wrapped
  arithmetic; materialize signed/ABI representation only at observable
  boundaries and prove it there. The historical research branch already
  has affine fast-forward; same-method C++ must also get it. Staging
  constant powers or composing a final-value-plus-observer contract are
  distinct questions, not wins on this scorecard.
- **Ray:** The ray data representation is not identical across
  languages. C++ indexes an immutable sphere table and Sylor's reference
  uses accessor comparison chains. The 4.37× is an equal-result workload
  gap, not an isolated backend penalty. A matched 2×2 test (table and
  accessors in both languages) precedes attribution. A separate algorithm
  opportunity is exact axis-separable slab staging per frame (x by
  column, y by row, z by sphere): preserve inclusive clipping, parallel
  sentinels and dynamic best-hit limits, charge construction and memory,
  fail closed on nonseparable camera geometry, and give optimized C++
  the same staged representation.
- **Stencil:** A dependency-cone plan already has native evidence with
  the same algorithm in optimized C++; see [separate note](SYLOR-STENCIL-CONE.md).
  Alias, row-address and operation-order facts should be admitted before
  SIMD, not inferred from `--cpu native` or obtained by loosening the
  existing reduction vectorizer.

Performance is evaluated after semantic admission. Keep per-scenario
runtime floors fixed when selecting for efficiency; a large gain in
one case cannot repay a protected regression elsewhere.
