# One private lexical snapshot for CST and parser

Research only, no normal CLI/default/bootstrapped compiler change.
Pinned b287e04fe118595f577f877fae29f70bb87a8133, seed
498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef.
Source-built focused ordinary frontend from the existing independent
node_code_tag provenance oracle. Replay using `bash replay.sh PIN WORK`
with a fresh scratch WORK. Individual final commands were executed;
the consolidated replay script was not repeated.

## Proof boundary

Existing CST masks source then lexes, projects lossy CST spans (without
EOF, exact Tk, all multiline tokens, or lexeme values). The parser
normalizes source, masks again, then lexes again. Retain the complete
private typed Token array, not the public CST span projection. Both
legacy masks own copied source. The certified scanner keeps the
original CST mask, sets its share flag only for strict profile, clears
on any actual f-string or outer-state block-comment opener, and retains
legacy scan/output/error order. This is stronger than no-fstring only:
CST has no block-comment skip, so a quote inside a block-comment
lookalike can hide a later f-string that parser_lex sees. Until first
divergence both scanners advance equivalently on quoted literals,
ordinary characters and strict line comments; admitted histories copy
the exact same original bytes with same offsets. UTF8/NUL and existing
CST validity checks remain. Strict normalization returns original
unchanged slice; compact/Script refused even when a canonical braced
Script happens to return that same slice. Unknown source stability
refuse; witness is valid for retained live initialized source unchanged
during one CST→parser invocation. Resolved modules, aliases, nested
interpolation, formatter remain separate: no cross-module/cross-alias
reuse, nested uses original parser_lex, formatter unchanged.

Transfer only private descriptor, preserve copied bytes for non-Str
and restore Str views from original normalized source exactly as old
parser_lex. Synthesized char integer and and/or lexemes stay synthesized;
no public CST or Normalized data layout changes. No "direct borrow raw
source" assumption or allocation leak-cleanup claim. Actual live AST
mutation check both modes: after root source alpha→zlpha and xy→zy,
old function name remains alpha, original string view becomes "zy";
second parse reads zlpha/"zy", old snapshot still alpha/"zy". No dangling
memory, mutable sources after parse remain legacy-equivalent in this
controlled witness. User-facing parser remains fallback unless future
ownership and performance admission is proved. Same-image off has
common handoff scaffolding but original mask/lex work; not a pristine
historical ELF. Three independent Astra 6.2 reviewers verified boundary;
read-only abstract scanner model 40k inputs, 34,292 accepted, no admitted
mask-byte discrepancy, 6 cases where block-comment divergence mattered
despite CST observing no f-string.

## Actual lex-entry diagnostic

Separate source-built count image with LEX|length at *actual lex
function entry*, not present in timed image. Exact output/diagnostics
both modes, order and length verified. Compiler parser test closure
28→14 lex entries (360,938 bytes avoided); encoder 12→6 (138,305 bytes),
x86 12→6 (155,197), optimizer 12→6 (128,135); actual native-codegen
closure **50→25 (1,359,684 bytes)**. Qualified same module imported twice:
6→3, 516 bytes avoided, retains independent token snapshots. Resource
variant 2→1 (282), empty 2→1. Compact Script 2→2, nested fstring 5→5,
block divergence 1→1, braced Script hash 2→2, invalid UTF8/NUL 0→0;
exact refusal/status preserved. Direct ordinary and multiline wire
controls 2→1. This removes whole lexer call, corresponding copied
parser mask and second final Token backing, not the separate first
mask/CST/layout pass. Do not add the previous lazy-mask savings again.
Removed bytes count actual repeated input lengths, not just unique
module lengths; all capacities from trace are accounting estimates
(final retained Token capacity ×56 byte layout), not allocator RSS.
EOF record remains; no claim full compiler bootstrap or runtime C++
benchmark. Self-application gains tracked independently.

## Correctness (separate trace image)
49 inputs (29 successes, 20 exact failures); byte-identical full
normalized text, CST line/token/layout/recovery rows, normalized
origin projections and full parser token wire, E/M/I/R/O event and
origin rows, AST JSON projection, stdout/stderr/status. 451,915 full
successful token records per mode; native-codegen alone 292,322,
43,213,851 bytes of exact serialized output. AST JSON is the existing
projection, not proof every typed/uninitialized AST payload bit matches.
Independent origin oracle recomputes 70,932 final origin records
(including direct/clone, exact span, stable semantic code and module
source bytes/closure/resource order), counts pinned roots and twice
qualified alias/resource cases. 79 actual admitted resolve invocations
across all cases, exact first/second token list length/final capacities.
Native-codegen admitted 25, each old/new same token count and capacity,
26,177,536 bytes (24.96 MiB) of second final token capacity avoided.
This is a derived allocation ledger, not a claim of measured live
peak nor cumulative allocation bytes. See lex-entry diagnostic,
actual RSS comparison and mutation witness separately.

## Whole focused parser measurements
Same executable off / repeat-off / on. 456 measured +24 warm processes,
19 randomized blocks on CPU0 across 8 cases, all exact UNIT+3 ID sample
results. wait4 process wall, CPU and peak RSS measured; exact detailed
trace separate. Native-codegen closure (25 modules, 1422 declarations,
139,735 origins): wall 2177.6→2026.6 ms, paired .914 [.870,.951],
17/19 faster (A/A .992 [.971,1.010]); CPU 2095.2→1952.4 ms, paired
.916 [.878,.955], 18/19; peak RSS 122,812→102,440 KiB, 19/19 lower
(19.89 MiB, paired .834). Parser test closure CPU 546→514 ms, paired
.942 [.907,.998], peak RSS 35,572→29,092 KiB, 19/19; wall result less
conclusive. x86 wall 197→185 ms, paired .941 [.929,.968] 17/19; CPU
paired .941 [.927,.962]; RSS 13,732→12,416 KiB 19/19. Optimizer wall
157→150 ms, paired .944 [.907,.996] 15/19, CPU .941 [.896,.995].
Encoder wall/CPU inconclusive despite smaller RSS (13,024→12,416 KiB).
Qualified small case modest CPU improvement, wall inconclusive. Compact
Script and actual nested fstring no handoff; CPU/wall noisy, protected
nonregression not proved (nested wall paired 1.019 [.918,1.207]).
No default promotion. This is actual parser front-end self-application,
not full compiler or generated program speed, and not a C++ comparison.

Additional late-interpolation protection: 220,101-byte source (5000
ordinary comment lines then real fstring). Both images enter lex
exactly 5 times with identical lengths 220101,220101,7,13,4. Exact UNIT
and diagnostic receipts. 57 measured +3 warm, 19 blocks same image,
wall paired 1.016 [.932,1.152], CPU 1.059 [.950,1.140], A/A wall .994
[.903,1.180], CPU 1.006 [.931,1.170]. Not an established 25% prior
lazy-prefix regression, but no protected nonregression claim.
