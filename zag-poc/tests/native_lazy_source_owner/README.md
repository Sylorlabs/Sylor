# Frozen source owner: avoid unnecessary parser mask materialization

**Experiment only.** Pinned main b287e04fe118595f577f877fae29f70bb87a8133,
seed 498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef.
Actual source-built frontend, not checked-in seed parsing for the trial, not
normal compiler CLI or bootstrap. Reproduce with `bash replay.sh PIN WORK`.
No change to production parser or defaults.

Existing `parser_lex` scans and pushes every source byte to a new retained
buffer, lexes it, then visits every token to restore original string
values. Pinned lexer only reads input; tokens may borrow source, but
and/or and char-to-integer values are synthesized. If contextual scanner
finds no actual fstring, masked bytes would be identical to original.
For explicitly retained immutable source, borrow original and keep
lexer's produced tokens, whose string values already refer to original.
Do not rebind canonical/synthetic values to source spans. On first mask
trigger copy the unchanged prefix into existing original materializer
then resume old scanner and restore strings as before. Both scanner
policies use exact existing literal/comment/fstring helpers. No
unbounded/dangling memory cases. Valid live initialized i32-sized source.

Three independent Astra 6.2 reviews found a semantic counterexample:
public mutable source snapshots previously retain non-Str bytes via copied
mask. Live mutable source "abc" after lex and mutation to "zbc" returns
"abc" from frozen=0 legacy fallback and "zbc" from an intentionally forced
borrow on the same still-live buffer. This is **not** safe general
admission. Keep legacy API for unproven ownership; retain immutability
and lifetime through every AST/token user including normalized source,
module and alias resolution, nested interpolation, and formatter. The
argv mode in the harness is only a trusted constrained test, not such
a production proof. No source mutation/free before consuming results.

Final same-image arms `off` original scanner unchanged, `repeat` same
off image A/A, `restore` lazy route plus old token-level restore loop
on no-mask input, `on` lazy route and skip redundant restore. Two
focused images were tested; checked-in evidence is the final image only.
The actual token-wire oracle (kind, line, col, offsets, length, exact
bytes) agrees in all three modes on 43 input cases, 385,372 successful
token rows per mode, plus exact late-fstring wire. Exact return/status
and diagnostic bytes for malformed inputs. 35 fixture AST JSON/status
comparisons (16 error cases); 3 real source closure AST JSON files
(std/list, selfhost/lex, selfhost/parse) matched all 3 arms, including
the 1,353,108-byte parser AST projection. AST JSON is not a full
CST/origin/effect proof. The mutation counterexample and 106,754 actual
identifier token pointer observations show original-source identity in
no-mask admitted fixtures, zero old. This is not a general pointer
identity equivalence; preserve fallback for unknown consumers.

Work accounting (source-derived push count + actual token/Str counts;
not retired instructions): across 22 successful no-mask cases,
1,564,663 input bytes no longer copied and 351,147 restore token visits
removed, 4,596 string value restorations unnecessary. Allocation
avoided once per admitted direct parser_lex invocation. A separate
zs_lex_source/CST eager mask remains. These are not whole compiler
totals; imported modules can cause repeated invocations.

CPU0, 19 randomized paired blocks x 10 cases x 4 arms = 760 measured
+40 warm, real lexer clock after file read with exact token count
and A/A, process wall separately. On vs off (paired median ratios with
order interval 5th–15th):
- typed.syl 41→35 ms, .837 [.750,.900], 17/19 faster; A/A 1.000.
  Restore/off .962, on/restore .853 (evidence of restore-loop role).
- ncodegen.syl 67→52 ms, .803 [.659,.922], 17/19; A/A .949.
  Restore/off .816, on/restore .979: most attribution to source copy.
- parse.syl 15→13 ms, .867 [.769,1.083], inconclusive.
- Actual interpolation bulk 16→15 ms, paired 1.00, inconclusive.
- Late interpolation after large unchanged prefix: 5→6 ms, paired
  1.25 [1.0,1.5], so protected performance floor fails.
- Tiny/normal nested fixture kernel clock too coarse.

Whole actual parser (parse_program incl normalized CST/imports, not
full compiler) 228 measured +12 warm, same arms/CPU, decl counts exact.
selfhost/parse 360→337 ms medians, paired .978 [.873,1.041],
A/A .971 [.873,1.074]; no attributable full-parse improvement.
Other two real parser inputs also inconclusive. No C/C++ comparison
because this measures self-application inside the existing compiler,
not equivalent output program throughput. No default promotion.

Next architectural question: CST already lexes via zs_lex_source and
projects shared tokens, then parser lexes normalized source again.
Could hand off complete tokens and keep one immutable source owner,
eliminating an entire redundant lexer pass rather than chasing push
cost. Require exact identity of normalized input and mask semantics
(strict/canonical brace vs compact Script, #-comments, block comments,
malformed interpolation) + source origins/AST/provenance, ownership
and fallback. Separate experiment and protected cases; no broad
equivalence assumed. Also use checked owner-scoped PathId/NameId from
native_owner_identity follow-up for actual typed alias/path proof reuse.
