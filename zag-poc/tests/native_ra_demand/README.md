# Demand-driven register promotion discovery

Pinned b287e04 native x86 register-allocation pass. The stock pass
collects every distinct negative qword frame load/store displacement
using linear list membership, even though downstream it can promote
only the first three eligible slots. That makes discovery quadratic
in distinct frame uses without a corresponding increase in the answer.

The two candidates preserve the old decision policy exactly:

- Demand: collect only the final minimum RBP LEA and exact negative
  x87-disqualified displacement set, then scan actual loads/stores
  in source order and stop once the first three distinct eligible
  displacements have been found. No candidate list/index is built.
- Fused: collect those same exclusion facts in the existing
  function-body shape validation scan. On refusal, discard partial
  facts and take the unchanged copy path. Use the same bounded
  selection prefix as demand mode.

For every displacement, eligibility depends only on final exclusion
facts. Therefore the first occurrence of an eligible displacement in
the original instruction stream has exactly the same order as its
appearance in the old deduplicated list. A duplicate already selected
is ignored; an ineligible displacement remains ineligible. The first
three choices suffice because the pool has exactly three entries.
The old predicate, frame displacement values (including irregular
abstract negative offsets), x87 set, positive/negative LEA handling,
callee-save/restore pool and rewriting are identical. This is not
a new alias rule. In particular, this does not repair or weaken the
existing minimum-LEA assumption, enable new registers, or grant
eligibility solely from an allocation region.

`bash replay.sh /path/to/pinned/zag-poc /path/to/new-scratch`
builds a same-image off/demand/fused pass driver and separately compiles
the unchanged pinned stock pass as the exact oracle. It builds a
pristine actual AST capture driver for the frozen source workloads.
The output of the register allocation stage, not just the chosen
slots, is matched byte-for-byte. A generated abstract record campaign
exercises late exclusion, duplicates, unusual offsets, and malformed
function shapes; it runs the compiler pass only, never the emitted
abstract program. Actual x87 fixtures use the pinned source examples
and likewise test only compiler records here, not any audio rendering.

## Recorded results

The original timed captures were made by the previously verified
frame-destination focused driver with its mode OFF. These are pre-RA
records, not selected or post-peephole records. A second pristine source-built
capture driver independently regenerated all 15 actual raw streams
byte-for-byte (recapture-evidence.json). Parser, lexer and encoder
original captured executables exited 0; the latter encoded 256 bytes,
which were checked but not executed. The compiler self-source
workloads are the pinned parser, lexer, and x86 encoder tests
(`selfhost/parse_test.syl`, `selfhost/lex_test.syl`,
`selfhost/native/x86_test.syl`), plus actual HTTP/1, inflate, ownership
path, aggregate ABI, layout and x87 cases. No normal CLI or self-host
build is claimed. This measures the pass when compiling actual source
workloads, not the runtime speed of generated apps.

Independent work-count model reproduces first-use selection on actual
and abstract input records. Across accepted functions of parser input,
187,717 total records, the old candidate-membership work is 6,193,514
equality comparisons, while the bounded selection checks already chosen
slots only 1,150 times (this is one category of work, not all operations).
Encoder input: 1,417,800 → 1,269; actual HTTP input:
270,772 → 228. Discovery/selection visits and x87 comparisons are
reported separately; rejected-body overhead, shared output rewriting
and memory initialization are not included in these modeled counts.
The original guard, fallback and output reconstruction remain intact.

Same-image paired CPU timings on core0; 19 shuffled blocks
(off, repeat-off, demand, fused), two warmup blocks, per-pass time
includes allocation and gathering but excludes byte oracle check,
output publication and output release (same for each route). Input
read/setup is outside. Each timed output was compared in the process
against the entire independently rebuilt stock output and each process
wrote verified full records; 163,628 measured +17,224 warmup pass
outputs exact across 15 actual cases. The 2,048-function abstract
campaign also has identical full records across all four modes
(stock and three flags), without running generated code.

| Actual source workload | Stock-route CPU median | Fused CPU median | Paired fused/off |
|--|--:|--:|--:|
| Parser test | 108.10ms | 41.27ms | 0.384 [0.343,0.467] |
| x86 encoder test | 41.06ms | 18.61ms | 0.448 [0.364,0.573] |
| Lexer test | 3.43ms | 1.37ms | 0.389 [0.322,0.558] |
| HTTP wire | 7.81ms | 3.89ms | 0.500 [0.477,0.572] |
| Inflate wire | 5.16ms | 3.44ms | 0.676 [0.610,0.694] |

The brackets are the fifth and fifteenth ordered paired ratios of
19 measurements, not a population confidence guarantee. All parser,
encoder, lexer and HTTP paired fused times beat baseline. Same-route
ranges are separately recorded, including drift in x86 timing.
Demand alone captures most of the gain; fusing scans is an independent
variant, not a claim that it always beats demand. A separate 13-block three-role check against the separately built
pristine stock pass confirms parser 0.371, encoder 0.467 and HTTP
0.566 median fused/stock ratios, with all full records exact; off/stock
medians 0.985, 0.903, 1.050 respectively. This is a cross-ELF control,
not the primary same-image comparison. Smaller controls
generally improve but some intervals overlap same-route noise and do
not establish the protected floor. Ratios describe this pass only,
not the complete compiler, bootstrap, Freedom, or optimized C++ rivalry.
Nothing changes a production default.

Next architectural work: record physical frame regions in a sidecar
and prove precise bounded address provenance at consumption sites.
Only then reconsider the global min-LEA fence and separately verify
new promotion eligibility. Retain the deterministic pool and all
conservative fallback paths.
