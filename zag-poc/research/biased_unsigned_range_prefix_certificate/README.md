# Archimedes exact signed-range work removal via unsigned biased-prefix certificate (inert source research V2)

V2 retains the exact independently reviewed V1 proof and utility sources, and adds only the review-requested bounded symmetric overwidth crossing refusal.

**Source-only, HOLD integration/execution.** This is a new bounded exact representation, not a micro instruction replacement, arbitrary precision claim, existing exact-rational/decimal/suffix/empty-row/Wasm work, or speed result. Actual `Sylorlabs/Sylor` codex/sylor-2027 source `1ad7d6c0709e3dbae877926a64e9e122da53b104` tree `9aa9f2eca3c7dff608459092698ae5fa0554f3a5`, direct actual parent ad3360b7fee4e4517022e491c5c6a84e2023a8fb, 4129 recursive entries complete. No active compiler source edit, compiler/native/CI/benchmark/SDK execution, strict/no-analyzer/purity workaround or production activation. Independent source review accepted this inert documentation and Sylor specimen. The exact common C17/C++20 reference text is preserved below as an unexecuted research control, not an additional tracked foreign oracle file. Existing strict product-tree HOLD is unchanged. The existing restrictive strict product tree and foreign oracle governance stay unchanged.

## Actual source/witness and narrow next admission

- `zag-poc/selfhost/native/asum_range.syl` actual blob90e422d6c8a78f4c287aa34dc6c6892ec39c25fb, 10,244 B SHA a50ca070aca431f198bf5d6fa55aa72ee84f894715448aed8b9b3f9bb5a20a4. L12–23 only v2 edition, explicit Archimedes math and no __op_i64 override. L39–76 source/actually lowered one-update compact-range shape, fresh previous local; L79–87 fresh direct inline i64 slot, not byref; L135–165 same-sign checked sum currently divides signed INT64_MAX by signed abs_pair and refuses product magnitude larger than signed max; L176–216 exact initial/turning/final prefix extrema, sign-separated sums, currently both must be representable as signed i64; L228–250 literal bounds/seed and guarded path. This is intentional conservative correctness, not a current wrong result: some legal sequential signed loops remain ordinary because the compiler's internal signed delta cannot represent them. 
- Actual short-bound parser `zag-poc/selfhost/parse.syl` blob1a58c7cf1c6c0b9221453503eb5b62582a14f884 L1028–1048 validates nonempty at most18 ASCII decimal digits, one unary minus over literal only; actual same range lowering L1101/1120. Do not widen these literal/AST/ownership checks. Actual parsed bound/seed numerical value domain |x| ≤ 999,999,999,999,999,999. This specimen accepts typed values to isolate arithmetic, does not reconstruct parser authority.
- Actual x86 `ncodegen.syl` bloba176bb7e925302a13c2841138d3615a11028f22e L7941–7967 checks exact range, seed, fresh slot, then existing literal constant/guarded/ordinary. For constant emits mov immediate signed returned accumulator plus store (previous seed initialization already emitted), returns lowered block length; L8020–8035 block skip and decimal facts reset remain existing semantics. Actual ARM `acodegen.syl` blobdb54a49e5e47ffb817eb849e9faf27d185fb0a3f L7603–7627 does same (immediate signed final accumulator/store). The strict dynamic fallback requires first0/stride1 and bounded i64 name or literal ≤ 2^32 L7962–7966/L7623–7627.
- Three exact ordinary user-workload controls: (a) 16 positive terms first576460752303423473, stop576460752303423505, step2, seed−1; sum is 2^63 (old signed proof refuses), every original prefix after seed fits, final INT64_MAX; (b) negative mirror seed0 gives INT64_MIN, old signed magnitude proof still refuses; (c) crossing −950000000000000000 to 950000000000000001 by 50000000000000000, seed +500000000000000000, 39 terms, turning prefix −9.5e18 and final delta0, original accumulator minimum −9e18 fits; old signed sum rejects both turning/suffix magnitudes, final-only trick is not a proof. Reverse mirror safe; zero seed in either direction must refuse even though final0 fits. These first/stride cases reach ordinary fallback in existing emitter (not first0/stride1). A purely arithmetic larger example first0, stop4400000000, step1, seed−500000000000000000, count4,400,000,000, delta9679999997800000000, final9179999997800000000: old signed proof refuses, literal dynamic fallback limit 4294967296 declines. **Never run that giant old ordinary loop as a bounded test**; long control is arithmetic certificate only, no time or measured execution claim.
- Source-level work removal if future exact integration is proven: existing constant emitter can use final signed i64 already calculated, replacing 16 or39 sequential loop increments and loop control in the admitted small examples with its existing one final constant materialization/store, preserving preceding seed initialization and all source checks. Large mathematical example predicts 4.4 billion eliminated sequential iterations only, not a runtime benchmark, and must not be used as a timing win or run uncontrolled. Optimized C/C++ may constant-fold these exact same fixed-input loops too; compare fairly.

**First prospective lane only:** old literal proof otherwise ordinary because bounded signed representation cannot prove it, and exact existing short literal first/last/stride/seed plus current CompactRange shape/fresh direct i64 and edition/override gates all still hold. Compute a new inert certificate and an exact signed final result; no change to guarded nonliteral seed, dynamic ranges, original fallback, error/effects, aliased/redeclared slot, capture/continue, override semantics, strict parser or default. Existing original already-proven constant cases remain as-is. The model can also apply a mathematical certificate to full i64 seeds for falsification, but do NOT admit those unless existing parser has a literal-short proof. Old representation failure alone is not permission to optimize arbitrary revisions. No active shared `asum_range.syl` emitter rewrite, optimizer registry or new flag. A future reviewed integration must prove all x86/ARM strict consumers and exact emitted semantics independently.

## Proof of the bounded representation

Let L = −2^63, H = 2^63−1 and W = 2^64−1. Every original accumulator state is seed + mathematical prefix P_k, including P_0=0. Safety of **all** signed states is equivalent to L ≤ seed+P_k ≤ H for every k. For monotone arithmetic progression summands (integer nonzero step), prefix increments can change sign at most once; extrema therefore occur at 0, the turning prefix after the first strictly same-sign segment, and final P_n (zero increments do not change them). This is the existing source's prefix argument, retained.

Let N=max(0,−minPrefixes) and Q=max(0,maxPrefixes), both exact nonnegative magnitudes. Translate seed into biased coordinate u=seed−L∈[0,W]. Safe iff N≤u≤W−Q. If either magnitude exceeds W or N>W−Q, no signed seed can accommodate all prefixes. No wider signed intermediate needed. For monotone sum, extrema are initial/final; for opposite-sign two segments, their magnitudes give exact differences between P_0, P_turn, P_n. A segment magnitude >W itself proves there is no feasible signed seed (its two endpoint prefix values differ by more than entire signed range), even if algebraic cancellation gives a small final total. Within W, form signed-magnitude total from two opposing magnitudes by subtraction of smaller from larger, canonical zero; no overflowing addition. Compute N and Q from initial0, turning and final signed magnitude and reject span if N>W−Q. For a proven seed, apply total by exact u64 add/subtract; it cannot wrap/underflow because final prefix was included in the certificate. Convert result back to signed with value-preserving branch casts.

- Endpoint and stride bound B=10^18−1: distance ≤2B<2^63; positive stride ≥1; hops=floor((distance−1)/stride), count=hops+1, hops*abs(step)≤distance−1, last within interval. Negating signed step/distance or first magnitude safe in this bounded domain. When actual endpoints opposite sign, cut=ceil(|first|/abs(step))≤hops, second is first point at/past zero, second−step last old-sign point. All these coordinates fit signed i64; no division by0, no negative truncation ambiguity after distance normalization. Empty direction returns zero before arithmetic; step0 ordinary refusal.
- Integer arithmetic progression sum product: pair=first+last has magnitude ≤2B, factor=count≥0. If factor even divide it by2; otherwise endpoints differ by an even number of steps, so pair is even (specimen checks). Halving exact. Pair absolute safe (pair never L). Nonnegative factors cast to u64; require a=0 or f≤W/a before multiply. Unsigned division and multiplication typed, product ≤W. No floating arithmetic or rounding, no wider native extension. This is wider range of *exact feasible prefix differences*, not arbitrary precision.
- Conversion is explicitly defined without out-of-range casts: if seed<0, signed seed−L is in [0,H], cast to u64. Otherwise cast nonnegative seed and add u64 2^63, result ≤W. For inverse u<2^63, cast known u≤H then add L signed safely; otherwise subtract unsigned 2^63 before cast, result ≤H. No negation of L, no unsigned bit reinterpretation of negative seed, no signed or unsigned wrap assumed. Existing syntax and intended unsigned arithmetic are grounded in `zag-poc/tests/unsigned_word/words.syl` blob5302f64ca929e7d91f7f201433931bf41088a724 (u64 hex constants and division/comparison exact controls), `pairs.syl` blob19566c23c9b8f2f2ce85f53203cbf816cf336c07 (independent unsigned division/control source) and `constant.syl` blob6d71e6ea21b2bc6d0a5f088c7203a826dc0600ae. These are source witnesses, not current target execution or strict multiplication/cast proof.
- Inert certificate constructor and apply separately refuse impossible span or delta outside declared extents; synthetic forged certificate control only demonstrates this elementary consistency check, NOT a trustworthy AST/provenance or compiler admission certificate from arbitrary input. Native and strict source/own compiler proof mandatory before any integration.

## Reviewer-requested overwidth crossing negative control

The additional fixed 77-term crossing ranges from −950,000,000,000,000,000 to +950,000,000,000,000,000 (exclusive stop +950,000,000,000,000,001), step +25,000,000,000,000,000. Its 38 negative terms sum −18,525,000,000,000,000,000 and 38 positive terms sum +18,525,000,000,000,000,000; an intervening zero gives 77 terms total and final delta zero. Either same-sign segment magnitude exceeds W=18,446,744,073,709,551,615 by 78,255,926,290,448,385. Therefore the exact prefix certificate itself must refuse, independently of seed. Even the largest possible seed H has turning state −9,301,627,963,145,224,193, below L by that same excess. Every smaller seed must also fail by or before that turn. The three guarded sequential controls use L, zero and H; independent mathematical checks predict first unsafe term respectively 1, 12, 36 (1-based), without executing a signed overflow. These are explicit bounded refusal checks only; never run the unsafe ordinary source loop unguarded. The minimum/maximum typed seed cases remain outside the short-literal admission lane. No optimizer or proof helper code changed; four new direct status checks in each inert source only.

## Independently calculated exact arithmetic controls

Exact integer arithmetic table (not Sylor/C/C++ execution); computed endpoints, count, turning and final prefixes using arbitrary-precision integer arithmetic in the review and checked each bounded row of ≤512 terms by independent sequential mathematical accumulation and min/max. Huge row deliberately no sequential execution. Full-width ±(2^64−1) 255-term rows exercise the independent mathematical apply model at signed min/max; **not** the first source literal-seed lane because their exact extreme initial seeds exceed the existing 18-digit syntax admission. Each source fixture explicitly asserts that distinction.

| specimen | seed | first | stop | step | count | min prefix | max prefix | delta | exact result or refusal |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| positive-exact-Hplus1 | -1 | 576460752303423473 | 576460752303423505 | 2 | 16 | 0 | 9223372036854775808 | 9223372036854775808 | 9223372036854775807 |
| positive-unsafe | 0 | 576460752303423473 | 576460752303423505 | 2 | 16 | 0 | 9223372036854775808 | 9223372036854775808 | REFUSE |
| negative-exact-L | 0 | -576460752303423473 | -576460752303423505 | -2 | 16 | -9223372036854775808 | 0 | -9223372036854775808 | -9223372036854775808 |
| negative-unsafe | -1 | -576460752303423473 | -576460752303423505 | -2 | 16 | -9223372036854775808 | 0 | -9223372036854775808 | REFUSE |
| cross-negative-first-safe | 500000000000000000 | -950000000000000000 | 950000000000000001 | 50000000000000000 | 39 | -9500000000000000000 | 0 | 0 | 500000000000000000 |
| cross-negative-first-unsafe | 0 | -950000000000000000 | 950000000000000001 | 50000000000000000 | 39 | -9500000000000000000 | 0 | 0 | REFUSE |
| cross-positive-first-safe | -500000000000000000 | 950000000000000000 | -950000000000000001 | -50000000000000000 | 39 | 0 | 9500000000000000000 | 0 | -500000000000000000 |
| cross-positive-first-unsafe | 0 | 950000000000000000 | -950000000000000001 | -50000000000000000 | 39 | 0 | 9500000000000000000 | 0 | REFUSE |
| full-width-positive | -9223372036854775808 | 72340172838076546 | 72340172838076801 | 1 | 255 | 0 | 18446744073709551615 | 18446744073709551615 | 9223372036854775807 |
| full-width-positive-refuse | -9223372036854775807 | 72340172838076546 | 72340172838076801 | 1 | 255 | 0 | 18446744073709551615 | 18446744073709551615 | REFUSE |
| full-width-negative | 9223372036854775807 | -72340172838076546 | -72340172838076801 | -1 | 255 | -18446744073709551615 | 0 | -18446744073709551615 | -9223372036854775808 |
| full-width-negative-refuse | 9223372036854775806 | -72340172838076546 | -72340172838076801 | -1 | 255 | -18446744073709551615 | 0 | -18446744073709551615 | REFUSE |
| too-wide | -9223372036854775808 | 999999999999999900 | 999999999999999920 | 1 | 20 | 0 | 19999999999999998190 | 19999999999999998190 | REFUSE |
| cross-segment-too-wide-min | -9223372036854775808 | -950000000000000000 | 950000000000000001 | 25000000000000000 | 77 | -18525000000000000000 | 0 | 0 | REFUSE |
| cross-segment-too-wide-zero | 0 | -950000000000000000 | 950000000000000001 | 25000000000000000 | 77 | -18525000000000000000 | 0 | 0 | REFUSE |
| cross-segment-too-wide-max | 9223372036854775807 | -950000000000000000 | 950000000000000001 | 25000000000000000 | 77 | -18525000000000000000 | 0 | 0 | REFUSE |
| normal-small | 0 | -5 | 6 | 2 | 6 | -9 | 0 | 0 | 0 |
| empty | 7 | 10 | 0 | 1 | 0 | 0 | 0 | 0 | 7 |
| long-literal | -500000000000000000 | 0 | 4400000000 | 1 | 4400000000 | 0 | 9679999997800000000 | 9679999997800000000 | 9179999997800000000 |

Additional model controls: conversions at signed endpoints and zero; zero step refusal; 19-digit endpoint refused; same-sign invalid odd-count pair parity refused; impossible synthetic prefix span (W plus1) and inconsistent forged delta rejected. Source fixture has one fixed stdout sentinel and unique nonzero failure status, no actual user data.

## Exact inert fixture sources

Prospective research-only standalone `biased_prefix_range.syl`: {"bytes":10555,"sha256":"f73c2584ec0f697c6ccb4d64c7304d36964c36c06af8cbe650fda04879bb55bd","gitBlob":"c0236a1afbae2c93dc9061a414dcc15469c857b7"}. No imports of actual compiler, no production integration, no native build; source syntax follows existing Sylor functions/struct/u64 examples. Source correctness under actual current strict compiler, type/overflow semantics and codegen remain untested.

```sylor
// Inert research specimen. No compiler imports, rewrites or activation.
struct UrMagnitude { proved: bool, negative: bool, mag: u64 }
struct UrCertificate { proved: bool, count: i64, need_neg: u64, need_pos: u64, delta: UrMagnitude }
struct UrResult { proved: bool, value: i64 }

fn ur_min() i64 { return 0 - 9223372036854775807 - 1; }
fn ur_max() i64 { return 9223372036854775807; }
fn ur_half() u64 { return 0x8000000000000000 as u64; }
fn ur_width() u64 { return 0xffffffffffffffff as u64; }
fn ur_short(x: i64) bool { return x >= 0 - 999999999999999999 && x <= 999999999999999999; }
fn ur_none() UrResult { return UrResult{.proved=false,.value=0}; }
fn ur_mag_none() UrMagnitude { return UrMagnitude{.proved=false,.negative=false,.mag=0}; }
fn ur_zero() UrMagnitude { return UrMagnitude{.proved=true,.negative=false,.mag=0}; }
fn ur_no_cert() UrCertificate {
    return UrCertificate{.proved=false,.count=0,.need_neg=0,.need_pos=0,.delta=ur_mag_none()};
}

// Both endpoints have bounded decimal magnitude; pair and its absolute value
// fit signed i64. Halving is exact; the product uses checked u64 magnitude.
fn ur_same_sign(first: i64, last: i64, count: i64) UrMagnitude {
    if (count < 0 || !ur_short(first) || !ur_short(last)) { return ur_mag_none(); }
    if (count == 0) { return ur_zero(); }
    if ((first < 0 && last > 0) || (first > 0 && last < 0)) { return ur_mag_none(); }
    let pair: i64 = first + last;
    let factor: i64 = count;
    if ((factor & 1) == 0) { factor = factor / 2; }
    else {
        if (pair % 2 != 0) { return ur_mag_none(); }
        pair = pair / 2;
    }
    let negative: bool = pair < 0;
    let absolute: i64 = pair;
    if (negative) { absolute = 0 - pair; }
    let a: u64 = absolute as u64;
    let f: u64 = factor as u64;
    if (a != 0 && f > ur_width() / a) { return ur_mag_none(); }
    let product: u64 = f * a;
    return UrMagnitude{.proved=true,.negative=negative && product != 0,.mag=product};
}

// The two parts of a crossing range have opposite signs (zero permitted).
fn ur_opposite(a: UrMagnitude, b: UrMagnitude) UrMagnitude {
    if (!a.proved || !b.proved) { return ur_mag_none(); }
    if (a.mag == 0) { return b; }
    if (b.mag == 0) { return a; }
    if (a.negative == b.negative) { return ur_mag_none(); }
    if (a.mag == b.mag) { return ur_zero(); }
    if (a.mag > b.mag) {
        return UrMagnitude{.proved=true,.negative=a.negative,.mag=a.mag-b.mag};
    }
    return UrMagnitude{.proved=true,.negative=b.negative,.mag=b.mag-a.mag};
}

fn ur_cert(count: i64, turn: UrMagnitude, total: UrMagnitude) UrCertificate {
    if (count < 0 || !turn.proved || !total.proved) { return ur_no_cert(); }
    let neg: u64 = 0;
    let pos: u64 = 0;
    if (turn.negative) { neg = turn.mag; } else { pos = turn.mag; }
    if (total.negative) {
        if (total.mag > neg) { neg = total.mag; }
    } else {
        if (total.mag > pos) { pos = total.mag; }
    }
    if (neg > ur_width() - pos) { return ur_no_cert(); }
    return UrCertificate{.proved=true,.count=count,.need_neg=neg,.need_pos=pos,.delta=total};
}

// Same endpoint domain, half-open direction and last-point arithmetic as
// actual asum_prefix_range. This specimen does not parse or approve syntax.
fn ur_prove(first: i64, stop: i64, step: i64) UrCertificate {
    if (!ur_short(first) || !ur_short(stop) || !ur_short(step) || step == 0) { return ur_no_cert(); }
    if ((step > 0 && first >= stop) || (step < 0 && first <= stop)) {
        return ur_cert(0,ur_zero(),ur_zero());
    }
    let distance: i64 = stop - first;
    let stride: i64 = step;
    if (step < 0) { distance = 0 - distance; stride = 0 - step; }
    let hops: i64 = (distance - 1) / stride;
    let last: i64 = first + hops * step;
    let count: i64 = hops + 1;
    if ((first >= 0 && last >= 0) || (first <= 0 && last <= 0)) {
        return ur_cert(count,ur_zero(),ur_same_sign(first,last,count));
    }
    let magnitude: i64 = first;
    if (first < 0) { magnitude = 0 - first; }
    let cut: i64 = 1 + (magnitude - 1) / stride;
    let second: i64 = first + cut * step;
    let prefix: UrMagnitude = ur_same_sign(first,second-step,cut);
    let suffix: UrMagnitude = ur_same_sign(second,last,count-cut);
    return ur_cert(count,prefix,ur_opposite(prefix,suffix));
}

// The casts are value preserving in each branch; no negation of signed MIN,
// no conversion of an out-of-range u64 to i64, no signed wrap dependence.
fn ur_bias(seed: i64) u64 {
    if (seed < 0) { return (seed - ur_min()) as u64; }
    return ur_half() + (seed as u64);
}
fn ur_unbias(value: u64) i64 {
    if (value < ur_half()) { return ur_min() + (value as i64); }
    return (value - ur_half()) as i64;
}

fn ur_apply(seed: i64, cert: UrCertificate) UrResult {
    if (!cert.proved || !cert.delta.proved || cert.need_neg > ur_width() - cert.need_pos) {
        return ur_none();
    }
    if ((cert.delta.negative && cert.delta.mag > cert.need_neg) ||
        (!cert.delta.negative && cert.delta.mag > cert.need_pos)) { return ur_none(); }
    let position: u64 = ur_bias(seed);
    if (position < cert.need_neg || position > ur_width() - cert.need_pos) { return ur_none(); }
    if (cert.delta.negative) { position = position - cert.delta.mag; }
    else { position = position + cert.delta.mag; }
    return UrResult{.proved=true,.value=ur_unbias(position)};
}

// Proposed first admission boundary: the actual parser separately requires
// an ordinary short literal seed and bounds, not a dynamic/guarded seed.
fn ur_literal(seed: i64, first: i64, stop: i64, step: i64) UrResult {
    if (!ur_short(seed)) { return ur_none(); }
    return ur_apply(seed,ur_prove(first,stop,step));
}

// Independent bounded sequential checked model. Never take a huge loop here.
// Test-only domain permits any signed seed but only short endpoints/stride.
fn ur_brute(seed: i64, first: i64, stop: i64, step: i64) UrResult {
    if (!ur_short(first) || !ur_short(stop) || !ur_short(step) || step == 0) { return ur_none(); }
    let value: i64 = seed;
    let item: i64 = first;
    let count: i64 = 0;
    while ((step > 0 && item < stop) || (step < 0 && item > stop)) {
        if (count == 512) { return ur_none(); }
        if ((item > 0 && value > ur_max()-item) ||
            (item < 0 && value < ur_min()-item)) { return ur_none(); }
        value = value + item;
        item = item + step;
        count = count + 1;
    }
    return UrResult{.proved=true,.value=value};
}

fn ur_control(seed: i64, first: i64, stop: i64, step: i64, safe: bool, answer: i64, literal: bool) bool {
    let actual: UrResult = ur_apply(seed,ur_prove(first,stop,step));
    let oracle: UrResult = ur_brute(seed,first,stop,step);
    if (actual.proved != safe || oracle.proved != safe) { return false; }
    if (safe && (actual.value != answer || oracle.value != answer)) { return false; }
    let admitted: UrResult = ur_literal(seed,first,stop,step);
    if (admitted.proved != literal) { return false; }
    return !literal || admitted.value == answer;
}

pub fn main() i32 {
    if (ur_bias(ur_min()) != 0 || ur_bias(0 - 1) != ur_half() - 1 ||
        ur_bias(0) != ur_half() || ur_bias(ur_max()) != ur_width()) { return 1; }
    if (ur_unbias(0) != ur_min() || ur_unbias(ur_half()-1) != 0-1 ||
        ur_unbias(ur_half()) != 0 || ur_unbias(ur_width()) != ur_max()) { return 2; }
    if (!ur_control(0 - 1,576460752303423473,576460752303423505,2,true,ur_max(),true)) { return 3; }
    if (!ur_control(0,576460752303423473,576460752303423505,2,false,0,false)) { return 4; }
    if (!ur_control(0,0 - 576460752303423473,0 - 576460752303423505,0 - 2,true,ur_min(),true)) { return 5; }
    if (!ur_control(0 - 1,0 - 576460752303423473,0 - 576460752303423505,0 - 2,false,0,false)) { return 6; }
    if (!ur_control(500000000000000000,0 - 950000000000000000,950000000000000001,50000000000000000,true,500000000000000000,true)) { return 7; }
    if (!ur_control(0,0 - 950000000000000000,950000000000000001,50000000000000000,false,0,false)) { return 8; }
    if (!ur_control(0 - 500000000000000000,950000000000000000,0 - 950000000000000001,0 - 50000000000000000,true,0 - 500000000000000000,true)) { return 9; }
    if (!ur_control(0,950000000000000000,0 - 950000000000000001,0 - 50000000000000000,false,0,false)) { return 10; }
    if (!ur_control(ur_min(),72340172838076546,72340172838076801,1,true,ur_max(),false)) { return 11; }
    if (!ur_control(0 - 9223372036854775807,72340172838076546,72340172838076801,1,false,0,false)) { return 12; }
    if (!ur_control(ur_max(),0 - 72340172838076546,0 - 72340172838076801,0 - 1,true,ur_min(),false)) { return 13; }
    if (!ur_control(9223372036854775806,0 - 72340172838076546,0 - 72340172838076801,0 - 1,false,0,false)) { return 14; }
    if (!ur_control(ur_min(),999999999999999900,999999999999999920,1,false,0,false)) { return 15; }
    if (!ur_control(0,0 - 5,6,2,true,0,true)) { return 16; }
    if (!ur_control(7,10,0,1,true,7,true)) { return 17; }
    // Long positive range: exact arithmetic certificate only, NO brute loop.
    let long_cert: UrCertificate = ur_prove(0,4400000000,1);
    let result: UrResult = ur_literal(0-500000000000000000,0,4400000000,1);
    if (!long_cert.proved || long_cert.count != 4400000000 || long_cert.need_neg != 0 ||
        long_cert.need_pos != (0x865644b60ea6aa00 as u64) ||
        !result.proved || result.value != 9179999997800000000) { return 18; }

    if (ur_literal(0,0,10,0).proved || ur_literal(0,0,1000000000000000000,1).proved ||
        ur_same_sign(1,2,3).proved) { return 19; }
    let bad: UrCertificate = ur_cert(2,
        UrMagnitude{.proved=true,.negative=true,.mag=ur_width()},
        UrMagnitude{.proved=true,.negative=false,.mag=1});
    if (bad.proved) { return 20; }
    let forged: UrCertificate = UrCertificate{.proved=true,.count=1,.need_neg=0,.need_pos=0,
        .delta=UrMagnitude{.proved=true,.negative=false,.mag=1}};
    if (ur_apply(0,forged).proved) { return 21; }
    // Both opposing segments exceed the entire signed range, although net is zero.
    if (ur_prove(0 - 950000000000000000,950000000000000001,25000000000000000).proved) { return 22; }
    if (!ur_control(ur_min(),0 - 950000000000000000,950000000000000001,25000000000000000,false,0,false)) { return 23; }
    if (!ur_control(0,0 - 950000000000000000,950000000000000001,25000000000000000,false,0,false)) { return 24; }
    if (!ur_control(ur_max(),0 - 950000000000000000,950000000000000001,25000000000000000,false,0,false)) { return 25; }
    _zag_println("biased prefix range witness ok");
    return 0;
}
```

Separate shared foreign control `biased_prefix_range_control.c`, same text intended for C17 and C++20, exact {"bytes":10088,"sha256":"93ebb4dec8c64a5ffd10a425b5f5026c4b9652667dda631906a52e2e6949c7e6","gitBlob":"e46f4460e0e1637be8237fad57b391f7ff0685a7"}. Bounded checked sequential reference for small rows, identical formula and status controls; no __int128 or signed-overflow dependence. Keep this in already owner-approved separate research reference environment only, not new foreign implementation in strict product tree. No compilation/run.

```c
/* Shared C17/C++20 exact control; no wider integer extension or signed wrap. */
#include <stdbool.h>
#include <stdint.h>
#include <limits.h>
#include <stdio.h>

typedef struct { bool proved, negative; uint64_t mag; } UrMagnitude;
typedef struct {
    bool proved;
    int64_t count;
    uint64_t need_neg, need_pos;
    UrMagnitude delta;
} UrCertificate;
typedef struct { bool proved; int64_t value; } UrResult;

static bool ur_short(int64_t x) {
    return x >= -INT64_C(999999999999999999) && x <= INT64_C(999999999999999999);
}
static UrMagnitude ur_mag(bool ok, bool negative, uint64_t mag) {
    UrMagnitude r = {ok, negative, mag};
    return r;
}
static UrMagnitude ur_zero(void) { return ur_mag(true, false, 0); }
static UrMagnitude ur_mag_none(void) { return ur_mag(false, false, 0); }
static UrCertificate ur_no_cert(void) {
    UrCertificate r = {false, 0, 0, 0, {false, false, 0}};
    return r;
}
static UrResult ur_result(bool ok, int64_t value) {
    UrResult r = {ok, value};
    return r;
}
static UrResult ur_none(void) { return ur_result(false, 0); }
static UrMagnitude ur_same_sign(int64_t first, int64_t last, int64_t count) {
    if (count < 0 || !ur_short(first) || !ur_short(last)) return ur_mag_none();
    if (count == 0) return ur_zero();
    if ((first < 0 && last > 0) || (first > 0 && last < 0)) return ur_mag_none();
    int64_t pair = first + last, factor = count;
    if ((factor & 1) == 0) factor /= 2;
    else {
        if (pair % 2 != 0) return ur_mag_none();
        pair /= 2;
    }
    const bool negative = pair < 0;
    const uint64_t a = (uint64_t)(negative ? -pair : pair);
    const uint64_t f = (uint64_t)factor;
    if (a != 0 && f > UINT64_MAX / a) return ur_mag_none();
    const uint64_t product = f * a;
    return ur_mag(true, negative && product != 0, product);
}
static UrMagnitude ur_opposite(UrMagnitude a, UrMagnitude b) {
    if (!a.proved || !b.proved) return ur_mag_none();
    if (a.mag == 0) return b;
    if (b.mag == 0) return a;
    if (a.negative == b.negative) return ur_mag_none();
    if (a.mag == b.mag) return ur_zero();
    if (a.mag > b.mag) return ur_mag(true, a.negative, a.mag - b.mag);
    return ur_mag(true, b.negative, b.mag - a.mag);
}
static UrCertificate ur_cert(int64_t count, UrMagnitude turn, UrMagnitude total) {
    if (count < 0 || !turn.proved || !total.proved) return ur_no_cert();
    uint64_t neg = 0, pos = 0;
    if (turn.negative) neg = turn.mag; else pos = turn.mag;
    if (total.negative) { if (total.mag > neg) neg = total.mag; }
    else { if (total.mag > pos) pos = total.mag; }
    if (neg > UINT64_MAX - pos) return ur_no_cert();
    UrCertificate r = {true, count, neg, pos, total};
    return r;
}
static UrCertificate ur_prove(int64_t first, int64_t stop, int64_t step) {
    if (!ur_short(first) || !ur_short(stop) || !ur_short(step) || step == 0) return ur_no_cert();
    if ((step > 0 && first >= stop) || (step < 0 && first <= stop))
        return ur_cert(0, ur_zero(), ur_zero());
    int64_t distance = stop - first, stride = step;
    if (step < 0) { distance = -distance; stride = -step; }
    const int64_t hops = (distance - 1) / stride;
    const int64_t last = first + hops * step, count = hops + 1;
    if ((first >= 0 && last >= 0) || (first <= 0 && last <= 0))
        return ur_cert(count, ur_zero(), ur_same_sign(first, last, count));
    const int64_t magnitude = first < 0 ? -first : first;
    const int64_t cut = 1 + (magnitude - 1) / stride;
    const int64_t second = first + cut * step;
    const UrMagnitude prefix = ur_same_sign(first, second - step, cut);
    const UrMagnitude suffix = ur_same_sign(second, last, count - cut);
    return ur_cert(count, prefix, ur_opposite(prefix, suffix));
}
static uint64_t ur_bias(int64_t seed) {
    if (seed < 0) return (uint64_t)(seed - INT64_MIN);
    return UINT64_C(0x8000000000000000) + (uint64_t)seed;
}
static int64_t ur_unbias(uint64_t value) {
    if (value < UINT64_C(0x8000000000000000)) return INT64_MIN + (int64_t)value;
    return (int64_t)(value - UINT64_C(0x8000000000000000));
}
static UrResult ur_apply(int64_t seed, UrCertificate cert) {
    if (!cert.proved || !cert.delta.proved || cert.need_neg > UINT64_MAX - cert.need_pos)
        return ur_none();
    if ((cert.delta.negative && cert.delta.mag > cert.need_neg) ||
        (!cert.delta.negative && cert.delta.mag > cert.need_pos)) return ur_none();
    uint64_t position = ur_bias(seed);
    if (position < cert.need_neg || position > UINT64_MAX - cert.need_pos) return ur_none();
    if (cert.delta.negative) position -= cert.delta.mag; else position += cert.delta.mag;
    return ur_result(true, ur_unbias(position));
}
static UrResult ur_literal(int64_t seed, int64_t first, int64_t stop, int64_t step) {
    if (!ur_short(seed)) return ur_none();
    return ur_apply(seed, ur_prove(first, stop, step));
}
/* Independent bounded sequential exact control, not used for huge counts. */
static UrResult ur_brute(int64_t seed, int64_t first, int64_t stop, int64_t step) {
    if (!ur_short(first) || !ur_short(stop) || !ur_short(step) || step == 0) return ur_none();
    int64_t value = seed, item = first, count = 0;
    while ((step > 0 && item < stop) || (step < 0 && item > stop)) {
        if (count == 512) return ur_none();
        if ((item > 0 && value > INT64_MAX - item) ||
            (item < 0 && value < INT64_MIN - item)) return ur_none();
        value += item;
        item += step;
        ++count;
    }
    return ur_result(true, value);
}
static bool ur_control(int64_t seed, int64_t first, int64_t stop, int64_t step,
                       bool safe, int64_t answer, bool literal) {
    const UrResult actual = ur_apply(seed, ur_prove(first, stop, step));
    const UrResult oracle = ur_brute(seed, first, stop, step);
    if (actual.proved != safe || oracle.proved != safe) return false;
    if (safe && (actual.value != answer || oracle.value != answer)) return false;
    const UrResult admitted = ur_literal(seed, first, stop, step);
    return admitted.proved == literal && (!literal || admitted.value == answer);
}
int main(void) {
    const uint64_t half = UINT64_C(0x8000000000000000);
    if (ur_bias(INT64_MIN) != 0 || ur_bias(-1) != half-1 ||
        ur_bias(0) != half || ur_bias(INT64_MAX) != UINT64_MAX) return 1;
    if (ur_unbias(0) != INT64_MIN || ur_unbias(half-1) != -1 ||
        ur_unbias(half) != 0 || ur_unbias(UINT64_MAX) != INT64_MAX) return 2;
    if (!ur_control(-INT64_C(1), INT64_C(576460752303423473), INT64_C(576460752303423505), INT64_C(2), true, INT64_MAX, true)) return 3;
    if (!ur_control(INT64_C(0), INT64_C(576460752303423473), INT64_C(576460752303423505), INT64_C(2), false, 0, false)) return 4;
    if (!ur_control(INT64_C(0), -INT64_C(576460752303423473), -INT64_C(576460752303423505), -INT64_C(2), true, INT64_MIN, true)) return 5;
    if (!ur_control(-INT64_C(1), -INT64_C(576460752303423473), -INT64_C(576460752303423505), -INT64_C(2), false, 0, false)) return 6;
    if (!ur_control(INT64_C(500000000000000000), -INT64_C(950000000000000000), INT64_C(950000000000000001), INT64_C(50000000000000000), true, INT64_C(500000000000000000), true)) return 7;
    if (!ur_control(INT64_C(0), -INT64_C(950000000000000000), INT64_C(950000000000000001), INT64_C(50000000000000000), false, 0, false)) return 8;
    if (!ur_control(-INT64_C(500000000000000000), INT64_C(950000000000000000), -INT64_C(950000000000000001), -INT64_C(50000000000000000), true, -INT64_C(500000000000000000), true)) return 9;
    if (!ur_control(INT64_C(0), INT64_C(950000000000000000), -INT64_C(950000000000000001), -INT64_C(50000000000000000), false, 0, false)) return 10;
    if (!ur_control(INT64_MIN, INT64_C(72340172838076546), INT64_C(72340172838076801), INT64_C(1), true, INT64_MAX, false)) return 11;
    if (!ur_control(-INT64_C(9223372036854775807), INT64_C(72340172838076546), INT64_C(72340172838076801), INT64_C(1), false, 0, false)) return 12;
    if (!ur_control(INT64_MAX, -INT64_C(72340172838076546), -INT64_C(72340172838076801), -INT64_C(1), true, INT64_MIN, false)) return 13;
    if (!ur_control(INT64_C(9223372036854775806), -INT64_C(72340172838076546), -INT64_C(72340172838076801), -INT64_C(1), false, 0, false)) return 14;
    if (!ur_control(INT64_MIN, INT64_C(999999999999999900), INT64_C(999999999999999920), INT64_C(1), false, 0, false)) return 15;
    if (!ur_control(INT64_C(0), -INT64_C(5), INT64_C(6), INT64_C(2), true, INT64_C(0), true)) return 16;
    if (!ur_control(INT64_C(7), INT64_C(10), INT64_C(0), INT64_C(1), true, INT64_C(7), true)) return 17;
    const UrCertificate long_cert = ur_prove(0, INT64_C(4400000000), 1);
    const UrResult result = ur_literal(-INT64_C(500000000000000000), 0, INT64_C(4400000000), 1);
    if (!long_cert.proved || long_cert.count != INT64_C(4400000000) ||
        long_cert.need_neg != 0 || long_cert.need_pos != UINT64_C(0x865644b60ea6aa00) ||
        !result.proved || result.value != INT64_C(9179999997800000000)) return 18;
    if (ur_literal(0, 0, 10, 0).proved ||
        ur_literal(0, 0, INT64_C(1000000000000000000), 1).proved ||
        ur_same_sign(1, 2, 3).proved) return 19;
    const UrCertificate bad = ur_cert(2, ur_mag(true, true, UINT64_MAX), ur_mag(true, false, 1));
    if (bad.proved) return 20;
    const UrCertificate forged = {true, 1, 0, 0, {true, false, 1}};
    if (ur_apply(0, forged).proved) return 21;
    /* Both opposing segments exceed the entire signed range, although net is zero. */
    if (ur_prove(-INT64_C(950000000000000000), INT64_C(950000000000000001), INT64_C(25000000000000000)).proved) return 22;
    if (!ur_control(INT64_MIN, -INT64_C(950000000000000000), INT64_C(950000000000000001), INT64_C(25000000000000000), false, 0, false)) return 23;
    if (!ur_control(0, -INT64_C(950000000000000000), INT64_C(950000000000000001), INT64_C(25000000000000000), false, 0, false)) return 24;
    if (!ur_control(INT64_MAX, -INT64_C(950000000000000000), INT64_C(950000000000000001), INT64_C(25000000000000000), false, 0, false)) return 25;
    puts("biased prefix range witness ok");
    return 0;
}
```

## Ordinary falsification plan, future authorized real environment only

1. Independent source critic checks every proof bound, signed conversion, exact expected values, C17/C++20 identical source shape, actual parser/call sites and type/ownership boundaries. Both source specimens must pass exact ordinary strict compiler/toolchain policy and existing product purity constraints. If strict current Sylor source cannot build normally or target checked unsigned multiplication/division/casts fail, HOLD. Do not use any alternative reduced checkout, native SDK or --no-analyze bypass. Existing `zag-poc/tests/run_archimedes_range_sum.sh` blob6e7485acb78fb68cbc7292dd5254a22adc36748c is actual historical source showing math flags, safety and prior fixtures, but it expressly invokes --no-analyze; **do not run or copy that bypass workflow for this candidate**. Use only the approved ordinary full analyzer/build path after the separate governance blocker is legitimately resolved.
2. After genuine authorized source-only review, separately compile exact standalone Sylor specimen in ordinary strict default and checked profiles for supported targets; exact output `biased prefix range witness ok\n`, exit0, stderr0, all failures red. Compile same shared reference C as C17 and C++20 with standard signed/unsigned semantics (no fast-math, no extension-dependent wider math), same fixed outputs/status and independent mathematical controls; include optimized C17/C++20 `-O3 -march=native` equivalently where valid, no unfair volatile/noinline handicap. Native results not available now. Test actual typed unsigned product at full width, signed casts and negative controls, emit/disassembly only after actual lawful strict checks.
3. Only if standalone proof passes, independently propose exact narrow integration on existing literal constant path preserving all current guards and prior ordinary fallback. Strict real source examples use `def fn() -> i64:\n    total: i64 = -1\n    for i in range(576460752303423473, 576460752303423505, 2):\n        total += i\n    return total` and analogous 16-term negative, 39-term cross/reverse with safe/unsafe seeds above. The new 77-term overwidth crossing is a certificate refusal and independent guarded sequential control only; do not execute its unguarded unsafe ordinary loop. Compare original math off/on versus new candidate under ordinary strict default/checked; exact statuses/stdout/stderr and effects (seed evaluated once, no extra evaluations); unsafe original fallback and checked traps preserved, no broad grammar, dynamic/no-literal/aliased/re-let/override/call/continue/user effects changes. Use current native x86+ARM and full existing official tests when supported, no partial acceptance. No huge baseline loop. Existing protected entire range suite and strict self-host/fixpoint must still pass; no G3/recursive improvement or default gate claim from focused proof.
4. Compare actual emitted loop vs exact constant emitted result only when accepted and same strict semantics, record both optimized C/C++ controls. Since compiler optimization may fold the same fixed cases, no automatic claim faster than C, C++ or previous Sylor. Benchmark fair ordinary full workloads separately, existing strict profile and artifact identity unchanged; no extrapolation from source work counts.

Disposition: bounded arithmetic idea appears to remove unnecessary ordinary loop work for a genuine currently conservative exact-representation refusal, without approximate math, solely as inert source proof. No native/compiler behavior/security/default or performance measurement established.
