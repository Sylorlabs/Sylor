# Exact decimal carry certificate: work removal in an actual mixed-scale workload

Scope: source and hosted mathematical model only, no compiler/native build, source mutation, timing, production policy or push. Current public codex/sylor-2027 ref e060fb7944434058cda3caa642383350c43aba2a independently fetched. User's exact-by-default goal remains incomplete: ordinary fraction current-native README (blob 8cddba7f8ebaed9613ea595b6823d1da5cabd7e0) documents actual eight earlier CLI cases, decimal additive control exact, multiplication/division binary approximate, (1/49)*49 gives 0.9999999999999999, unannotated 1/3 truncates; explicit integer/IEEE controls remain intentional. The V2 bulk scorecard README 6916375dcf32a29f7feace9e3df37c7387e7b443 has 7,340,032 exact/IEEE result checks and actual lower-work 17-instruction experimental affine leaf, but failed A/A timing gate and no comparative speed claim. Ordinary bounded fraction observer native status b4aebc9de1c797225dcdb2b67e1a26e0903690c0 already studied four vs two DIV per quotient/remainder and stable exact sorting; do not redo that scalar lane. Variable-tempo ownership evidence remains source/model-only.

## Existing representative signed decimal workload

Actual `zag-poc/std/decimal.syl` blob e7c9f8dca0116883b3bab46f558e043fe877aeb0 implements public owned decimal coefficient as little-endian base-10 digit bytes with separate exact scale/sign/status, no arithmetic rounding. Public add/sub (274–280) calls decimal_merge (190–272). It explicitly checks aligned width/scale and same-sign final carry before allocating result; if aligned span equals configured limit, decimal_has_final_carry (177–188) scans from low to high across every aligned digit, then decimal_merge repeats the arithmetic traversal to write result (227–247). Cannot skip cap status or change allocation order; this is a true redundant proof traversal.

The existing actual `zag-poc/tests/decimal/main.syl` (4b90203e22ce68b7c23e66e17485e11f7740c167) tests meaningful exact mixed-scale operations and near hard cap, actual wide carry/recovered subtraction, threshold 0.59+0.06-0.05, exact canonical text, status precedence, untouched error output and live allocation baseline. Its official `tests/run_decimal.sh` invokes ordinary and checked native with exact generated fixture: 4095 nines +1, 4096 nines +1 (refusal), and both(1,0.[4094 zeros]1), with expected exact sum and subtraction text. This last **4096-place aligned same-sign addition** already performs redundant full carry proof (4096 digit pairs) before actual generation. Leading aligned pair sums to 1, which kills any incoming carry, so one most-significant pair is sufficient. Source count only: 4096→1 prepass digit-pair visits, 4,095 avoided; actual digit-generation pass unchanged. Full 4096 nines +1 carries through all positions, so no unjustified improvement; must still refuse before allocation. 4095 nines +1 never invokes this prepass (span below limit), unchanged.

This is not a general runtime win or new mathematical invention; generate/propagate/kill is standard addition theory. New work is applying a compact exact certificate to actual decimal capacity admission, without hidden approximation, representation change, extra allocation, or data-dependent reordering of externally observable operations. It covers same-sign cap-bound mixed-scale inputs, NOT short ordinary operations below cap and NOT fraction multiplication/division. A second idea (fusing fractional-zero normalization into output pass) is intentionally separate to keep cost attribution clean.

## Exact certificate and source proposal

For aligned digit index i (low0), let s_i = a_i + b_i, 0..18. Carry recurrence c_(i+1) = 1 iff s_i + c_i >=10, c_0=0. If s_i>=10, output carry=1 irrespective of incoming; if s_i<=8, output carry=0 irrespective; if s_i==9, output carry equals incoming. Therefore overall final carry is determined by the most-significant non-propagating pair (first high→low s_i !=9), or zero if ALL sums are 9. At most span visits, same worst case, often vastly fewer. Do not use leading pair alone when it propagates. Internal decimal_digit handles out-of-range aligned positions as zero, exact current borrow API, no effects. This certificate does not require any cached state or operand mutation.

Replace exactly fn decimal_has_final_carry only, in a research candidate, with:

```syl
fn decimal_has_final_carry(left: @borrows *Decimal, right: @borrows *Decimal,
    left_shift: i32, right_shift: i32, span: i32) bool {
    // Most-significant decisive digit sum kills or generates outgoing carry.
    // Equal-nine positions only propagate; original incoming carry is zero.
    let index: i32 = span;
    while (index > 0) {
        index = index - 1;
        let a: i32 = decimal_digit(left, index - left_shift);
        let b: i32 = decimal_digit(right, index - right_shift);
        let sum: i32 = a + b;
        if (sum > 9) { return true; }
        if (sum < 9) { return false; }
    }
    return false;
}
```

All decimal_merge admission, allocation, sign/magnitude, arithmetic, borrow, status/failure, canonicalization and formatting untouched. Original failed inputs still propagate before helper; invalid explicit limit and scale/span refusal before helper; opposite signs never enter it; output allocation success/failure and allocation size unchanged. The result class is exact mathematical decimal, not float approximation.

## Hosted mathematical receipt (not actual source execution)

Independent recurrence vs high-to-low witness exhaustively tested all 137,560 sum sequences length1..4 over sums0..18; all match; 397,404 modeled pair visits avoided in aggregate. Separate 4,000 deterministic canonical signed-magnitude parsing/alignment positive-pair cases width1..128 with independently computed BigInt scaled integer final carry, all match. Old/new modeled pair visits 674,313→4,148 **conditional on helper invocation**; random corpus is not observed real caller frequency or timing. Actual fixture-derived examples + adversarial:
```json
{
  "exhaustiveSumSequences": 137560,
  "exhaustiveEliminatedPairs": 397404,
  "randomCanonicalPairs": 4000,
  "randomOldVisits": 674313,
  "randomNewVisits": 4148,
  "cases": [
    {
      "label": "actual near-hard-cap same sign",
      "span": 4096,
      "scale": 4095,
      "carry": 0,
      "oldVisits": 4096,
      "newVisits": 1
    },
    {
      "label": "actual full nines carry refusal",
      "span": 4096,
      "scale": 0,
      "carry": 1,
      "oldVisits": 4096,
      "newVisits": 4096
    },
    {
      "label": "all propagate no incoming carry",
      "span": 4,
      "scale": 0,
      "carry": 0,
      "oldVisits": 4,
      "newVisits": 4
    },
    {
      "label": "high kill despite lower generate",
      "span": 4,
      "scale": 0,
      "carry": 0,
      "oldVisits": 4,
      "newVisits": 1
    },
    {
      "label": "high generate despite low kill",
      "span": 4,
      "scale": 0,
      "carry": 1,
      "oldVisits": 4,
      "newVisits": 1
    },
    {
      "label": "zero against canonical frac",
      "span": 4,
      "scale": 4,
      "carry": 0,
      "oldVisits": 4,
      "newVisits": 1
    },
    {
      "label": "same sign cancellation not applicable?",
      "span": 2,
      "scale": 2,
      "carry": 0,
      "oldVisits": 2,
      "newVisits": 1
    }
  ]
}
```
Concrete falsifier to any simplistic high-digit test: 9999+1 at limit4 (top sum9 propagates all way to low sum10): must report limit, no result allocation. 9998+1 all sum9: no carry, success. 1209+1101 lower generates but high kills: no overflow. 9000+1000 high generate despite low kill. Full cap scale and zero alignment, exact written-zero/canonical limits preserved. No instrumented native work or speed ratio.

## Minimal future actual gate and fair same-plan comparator

1. Freeze actual branch and source SHA, one private experimental candidate changing only helper. Run official decimal/main fixture with original exact six CLI inputs in ordinary and checked variants (normal existing runner uses --no-analyze, so not a strict compiler check; preserve separate strict baseline). Require byte-identical stdout/exit/status, exact full output bytes, untouched short/error buffers, live allocation baseline, double-free refusal. Extend deterministic generated cases at explicit merge cap with all-propagating, first kill/generate, low carry after long high9s, mixed scales/signs, zero, negative both same sign and opposite sign fallback, actual 4096 width, parse limits and allocator failure control. Count prepass visits only in independent instrumented research lane; compare exact result/error before any timing.
2. Representative batch uses actual existing mixed-scale decimal add/sub and format workload (same signed Decimal semantics, variable input span and explicit per-row cap; include production-like short cents/scales unchanged, moderate 32–128 width where explicit precision cap matches width, near-cap fixture 4096). Do not pack only winning rows; protect carry-through/worst-case and all below-cap ordinary rows. Input text, parse/status, same digit storage, allocation, output format/checksum, call outputs and error order match. Separate parser/setup/format and end-to-end batch, exact same row order. Count actual helper calls, fallbacks, pair visits, allocations and native generated machine instructions. No timing on noisy host.
3. C17 and C++20 optimized same plan and identical public Decimal layout/grammar, exact base10 digit representation, same allocation/status/format; both baseline low→high and candidate high→low. `-O3 -march=native` host same executable input, C and C++ optimization flags equivalent; separate fastest mathematically equivalent exact competitor (e.g. decimal limbs with exact same status/precision, not libfloat) as second scorecard. No comparison against float as if equivalent semantics. Quiet A/A before/after, protected rows, randomized paired blocks, full oracle, no promotion if short-cents/worst-case tails regress. Candidate benefits C/C++ too, so work reduction is not proof Sylor beats them. Actual compiler gap elsewhere (ordinary rational duplicate DIV / affine caller stack work) remains a distinct engineering research lane.

Rejected faster-looking alternative for now: __ad27_cmp mixed compact/wide currently __ad27_wide materializes a compact temporary (decimal_runtime.syl 49–65,136–150) and potential interval certificate could order wide vs compact directly; but allocation failure E2705 is observable, and every wide producer including literal/integer/series needs exact canonical range proof. No hidden removal of that allocation/error or noncanonical invariant assumption; separate future design. User's no silent rounding requirement also bars treating finite decimal as general rational division. This carry certificate intentionally preserves current exact arithmetic semantics and all allocation/failure outcomes.


## Independent source/model review — research-only acceptance
The exact pinned public decimal implementation and official runner were read independently: decimal blob e7c9f8dca0116883b3bab46f558e043fe877aeb0, fixture 4b90203e22ce68b7c23e66e17485e11f7740c167. For well-formed immutable canonical operands, the most significant non-propagating pair controls carry: sum <=8 kills, >=10 generates, ==9 passes; all pairs equal nine implies initial zero. Effective signs after subtraction and zero admission matter, not just original signs. Independent signed/zero/mixed-scale/status/cap model against BigInt oracle passed 20,154 checks, including 4,636 cap admissions and 66 carry refusals. Modeled proof visits 92,905→30,852; not elapsed time. Official width4096 1+tiny needs one decisive visit; full nines carry refusal needs all4096. Refusal still invokes decimal_empty(status) and malloc(0), so the precise claim is no positive-result allocation. No preservation guarantee for constant-time/cache-read order (none in existing API), malformed/dangling/mutating raw Decimal outside constructor contract, or actual allocator failure until native controls. C17/C++20 same-plan old/new digit arrays, parse/cap/status/allocation/format, and strongest separate exact limb implementation; below-cap unchanged controls, wider internal cap only if valid, zero/effective signs and adversarial carry chain, allocator failure and whole workload timing with independent checks. Existing ordinary/checked runner's --no-analyze means its future result would not establish strict analyzer ownership proof. No native build, speed claim, production change, or qualification.
