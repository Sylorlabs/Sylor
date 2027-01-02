# Exact decimal digit-cap carry direction: independent mathematical receipt

Observed 2027-01-02, against actual Sylorlabs/Sylor origin 7dc5cb5c49cd0fe35122399292858a344ab9f9fb tree 43783c52fffb183826ae1bd351df45f5d55452d6. This is a distinct arithmetic question from the signed range-prefix enumeration at that commit (receipt blob 58b3510b892f53bc75c6cc4ddc2d81d835f9a613). It targets exact decimal resource-cap preflight, not range-loop or fraction-owner certificates. All evidence below is source inspection and a deterministic JavaScript BigInt mathematical model run inside the assistant's tool. **No native compiler, benchmark, strict gate, user program or modified production source ran.** No source or repository edits, and no runtime speed or acceptance claim.

## Exact source authority
* `zag-poc/std/decimal.syl`: 11,818 raw bytes, SHA-256 ca26bb67ba3a6c57376b372388c136b193532f3c4bdbaaaf63bb62d34633c2fb, Git blob e7c9f8dca0116883b3bab46f558e043fe877aeb0. Decimal representation is little-endian base-10 digit bytes, separate nonnegative scale and sign; only constructors establish invariants. Public cap 4,096, validated expanded policy 16,384. L137–140 decimal_digit returns zero in aligned gaps/outside coefficient; valid digit reads are 0…9. L177–188 existing decimal_has_final_carry scans all columns low-to-high. L190–224 decimal_merge checks left then right status; computes common scale and aligned span; rejects invalid cap, scale>cap or span>cap, zero span returns success; selects addition vs subtraction/cancellation; calls the carry preflight only for effective same-sign magnitude addition with span=limit. L226 onward allocates exactly original capacity once the original preflight passes, then computes identical digits and canonical normalization. The proposal does not change any of these surrounding conditions, status precedence, ownership, allocation sizes/order, signed zero, extrema, or actual arithmetic.
* `zag-poc/selfhost/exact_decimal.syl`: 11,244 bytes, SHA-256 cece6838740e0d629f3fbe8c262bbe92d936dca368b629e94dca3761c4f76717, blob 2ed62ea079e4045a34f3d1f087383fabb17b7a0b. L230–241 exact_decimal_eval evaluates both child expressions, applies sign for minus, calls the same decimal_merge(...,limit,true) at L237, frees both operands. This provides a real ordinary compiler constant-evaluation caller, not just a proposed benchmark. The changed predicate would also affect the public decimal_add/sub only when their existing preflight is reached.

## Proof and inert candidate
For each valid aligned column i, s_i=a_i+b_i∈[0,18]. Incoming carry c_i∈{0,1}, c_0=0; original c_(i+1)=1 iff s_i+c_i≥10. Thus s_i≤8 kills incoming carry, s_i≥10 generates carry, and s_i=9 propagates unchanged. The highest column whose sum is not 9 determines the final carry independently of every lower column: all columns above it are propagators. If all columns sum to 9, final carry remains zero. Scan from highest aligned column toward lowest, stop at the first decisive column, and return sum≥10. This is a proof for every finite valid span, not a statistical inference from the model. Aligned absent digits are still zero via the original accessor; original capacity guard yields span≤16,384 and scale/shift are bounded, so ordinary index decrement terminates at -1 and per-column sum cannot overflow i32. Reject unsupported/corrupt externally forged representations rather than claim new behavior outside the original constructor/ownership contract.

The following is the **unapplied** sole proposed body shape of decimal_has_final_carry; keep the exact existing signature:

```sylor
    let index: i32 = span - 1;
    while (index >= 0) {
        let sum: i32 = decimal_digit(left, index - left_shift) +
                       decimal_digit(right, index - right_shift);
        if (sum != 9) { return sum >= 10; }
        index = index - 1;
    }
    return false;
```

This changes only the pre-allocation Boolean witness. No scratch storage, no rearrangement of the expression tree, no rounded arithmetic, no shortcut that skips an actual operand evaluation or protected check. If carry is true, original decimal_empty(decimal_limit()) keeps existing refusal before result allocation. If false, the existing result allocation and full digit addition remain necessary. Cases below show why neither "highest digit alone" nor "any lower digit overflow" is a correct proof.

## Observed deterministic model
The exact JavaScript body below was evaluated once with the tool's JavaScript engine, no external dependencies, no random seed, and no filesystem/network/compiler activity. Its independent oracle uses the arbitrary-precision integer threshold `A+B >= 10^span`, not a carry recurrence. The forward recurrence separately models the current source; backward models the proposed proof. Raw shapes are configurations (not unique canonical decimals). It uses a mathematical BigInt reference, not a proposal to ship BigInt or a claim about native generated code. At width 1–3, exhaustively enumerate all pairs of padded base-10 nonnegative coefficients. In a separate full domain, exhaust raw digit widths 1 and 2, including written leading/trailing zeros and all decimal point positions (scales 0…width), canonicalize by the current mathematical rules, align to common scale, use operation limit=span for positive span, and exclude original early limit/zero cases from the actual preflight count. Those raw strings may have been parsed at a larger original limit before the operation's narrower cap; this is intentional. Both signs use the same magnitude carry; subtraction of opposite sign is covered as effective addition by the actual source, not claimed separately exhaustive.

| Aligned direct width | Configurations | Carry out | Original column visits | Candidate visits | Mismatches vs independent BigInt |
|---:|---:|---:|---:|---:|---:|
| 1 | 100 | 45 | 100 | 100 | 0 |
| 2 | 10,000 | 4,950 | 20,000 | 11,000 | 0 |
| 3 | 1,000,000 | 499,500 | 3,000,000 | 1,110,000 | 0 |
| Raw shape/scaled included boundary | 102,294 | 20,790 | 273,870 | 113,688 | 0 |

Raw shapes 320 × 320 = 102,400 total; 25 zero span and 81 scale exceeds span original preflight-ineligible. Of the included rows, 18,198 have at least one written leading zero, 90,198 have at least one fractional scale, and 12,978 have at least one normalized trailing fractional zero (counts overlap). Deterministic tests: 18 additional boundary cases plus one zero-span bypass. Combined counts: 1,112,412 boundary configurations, 525,295 carry out, 0 mismatches; 3,396,386→1,296,244 column visits. This is a model work count, not measured processor instructions, time, energy, whole addition, compiler time, or superiority to optimized C/C++.

Representative falsifiable controls:
* Cap 2, 95+6 must refuse: high sum 9 propagates, low 11 generates. A top-only shortcut would accept incorrectly.
* Cap 2, 24+16 must accept exact 40: low 10 generates, high 3 kills. Any-lower-overflow shortcut would refuse incorrectly.
* Cap 2, 50+50 refuses on the highest decisive generate, regardless of low zero.
* Cap 2, 94+5=99; 99+(-0)=99: all sums 9, zero initial carry, no overflow.
* Cap 2, 9.9+.1 and -9.9-.1 retain the original limit refusal before canonicalization even though exact mathematical output could later be formatted as signed 10. The proposal must not turn that refusal into acceptance. Cap 2, 2.4+1.6=4 succeeds: lower carry killed by high column.
* Cap 2, 0.99+0.1 refuses with aligned highest generate when both operands were parsed under a sufficient earlier input cap. Span below cap (95+6 at cap 3) must still accept 101 without this preflight; span over cap (1000-.001 at cap 4) must still refuse early; invalid right input preserves invalid status; two signed zeros remain canonical zero.
* At both 4,096 and 16,384 digits, deterministic high-kill and high-generate cases visit only one preflight column versus the whole width. All-9 propagation with low carry, all-9 without carry, and fractional carry chains visit every column and produce unchanged Boolean. Successful whole addition still has its full original digit pass. Long rows are not claims about frequency in real workloads.

Exact model body 4,356 UTF-8 bytes SHA-256 2993210ee0ece6ddf006eb17d1dbe67e164811cb12880d15c28bb61ea418fea7, exact no final LF inside the code fence; run as function body via `const result = new Function(body)(); console.log(JSON.stringify(result));`. Result compact JSON (no final LF) 3,319 bytes SHA-256 e256a969af1ba8d6f61a0096d7f3ba56c24b9af249ae5a75fb03e3939d1095d2. This records exact model output, not a native run.

```js
// Mathematical model only: decimal boundary carry; no filesystem or compiler.
const powers = Array.from({length: 7}, (_, i) => 10n ** BigInt(i));
const digits = (n, width) => {
  let d = [];
  for (let i=0;i<width;i++) { d.push(Number(n % 10n)); n /= 10n; }
  if (n!==0n) throw new Error('coefficient wider than aligned span');
  return d;
};
function forward(a,b) {
  let carry=0, visits=0;
  for (let i=0;i<a.length;i++) { carry=+(a[i]+b[i]+carry>=10); visits++; }
  return {carry,visits};
}
function backward(a,b) {
  let visits=0;
  for (let i=a.length-1;i>=0;i--) {
    const sum=a[i]+b[i]; visits++;
    if(sum!==9) return {carry:+(sum>=10),visits};
  }
  return {carry:0,visits};
}
function totals() { return {rows:0, carry:0, forwardVisits:0, backwardVisits:0, mismatches:0}; }
function compare(a,b,integerA,integerB,summary) {
  if(a.length!==b.length) throw new Error('misaligned arrays');
  const f=forward(a,b), r=backward(a,b);
  const cap=10n ** BigInt(a.length), expected=+((integerA+integerB)>=cap);
  summary.rows++; summary.carry+=expected;
  summary.forwardVisits+=f.visits; summary.backwardVisits+=r.visits;
  if(f.carry!==expected || r.carry!==expected) summary.mismatches++;
}
function normalize(raw,scale) {
  let n=BigInt(raw);
  if(n===0n) return {n:0n,scale:0,length:0};
  while(scale>0 && n%10n===0n){n/=10n;scale--;}
  return {n,scale,length:n.toString().length};
}
function align(a,b) {
  const scale=Math.max(a.scale,b.scale), la=scale-a.scale, lb=scale-b.scale,
    span=Math.max(a.length+la,b.length+lb);
  return {span,scale,integerA:a.n*10n**BigInt(la),integerB:b.n*10n**BigInt(lb)};
}
function shapeRows(maxWidth) {
  const rows=[];
  for(let width=1;width<=maxWidth;width++) {
    for(let i=0;i<10**width;i++) {
      const raw=String(i).padStart(width,'0');
      for(let scale=0;scale<=width;scale++) rows.push({raw,scale,canonical:normalize(raw,scale)});
    }
  }
  return rows;
}
const aligned=[];
for(let w of [1,2,3]) {
  const max=10**w, s=totals();
  const values=Array.from({length:max},(_,i)=>({n:BigInt(i),d:digits(BigInt(i),w)}));
  for(let a of values)for(let b of values)compare(a.d,b.d,a.n,b.n,s);
  aligned.push({width:w,...s});
}
const shape=shapeRows(2), scaled=totals();
let rawPairs=0, zeroSpan=0, scaleExceedsSpan=0, leadingZeroPairs=0,
  fractionalPairs=0, noncanonicalTrailingZeroPairs=0;
for(let a of shape)for(let b of shape) {
  rawPairs++;
  const q=align(a.canonical,b.canonical);
  if(q.span===0){zeroSpan++;continue;}
  // The source boundary preflight is reached only if scale<=limit=span.
  if(q.scale>q.span){scaleExceedsSpan++;continue;}
  if((a.raw.length>1&&a.raw[0]==='0')||(b.raw.length>1&&b.raw[0]==='0'))leadingZeroPairs++;
  if(a.scale>0||b.scale>0)fractionalPairs++;
  if(a.scale>a.canonical.scale||b.scale>b.canonical.scale)noncanonicalTrailingZeroPairs++;
  compare(digits(q.integerA,q.span),digits(q.integerB,q.span),q.integerA,q.integerB,scaled);
}
const deterministic=[];
const cases=[
 ['top-kill-low-generate','24',0,'16',0],
 ['top-generate-low-kill','50',0,'50',0],
 ['high-propagates-low-generates','95',0,'6',0],
 ['all-propagate','94',0,'5',0],
 ['all-nine-zero','99',0,'0',0],
 ['fractional-precanonical-limit','99',1,'1',1],
 ['fractional-kill-low-generates','24',1,'16',1],
 ['mixed-scale','099',2,'1',1],
 ['zero-span','0',0,'00',2],
];
for(let width of [4096,16384]) {
 cases.push(
  ['top-kill-'+width,'1'+'0'.repeat(width-2)+'9',0,'1',0],
  ['top-generate-'+width,'6'+'0'.repeat(width-1),0,'5'+'0'.repeat(width-1),0],
  ['carry-chain-'+width,'9'.repeat(width),0,'1',0],
  ['all-propagate-'+width,'5'.repeat(width),0,'4'.repeat(width),0],
  ['fractional-carry-chain-'+width,'9'.repeat(width),width-1,'0'.repeat(width-2)+'1',width-1],
 );
}
for(let [name,rawA,scaleA,rawB,scaleB] of cases) {
 const q=align(normalize(rawA,scaleA),normalize(rawB,scaleB)),s=totals();
 if(q.span===0||q.scale>q.span){
  deterministic.push({name,span:q.span,scale:q.scale,path:q.span===0?'zero':'preflight-ineligible',...s});continue;
 }
 compare(digits(q.integerA,q.span),digits(q.integerB,q.span),q.integerA,q.integerB,s);
 deterministic.push({name,span:q.span,scale:q.scale,path:'boundary',...s});
}
return {aligned, scaled:{rawShapes:shape.length, rawPairs, zeroSpan, scaleExceedsSpan,leadingZeroPairs,fractionalPairs,noncanonicalTrailingZeroPairs,...scaled}, deterministic};
```

```json
{"aligned":[{"width":1,"rows":100,"carry":45,"forwardVisits":100,"backwardVisits":100,"mismatches":0},{"width":2,"rows":10000,"carry":4950,"forwardVisits":20000,"backwardVisits":11000,"mismatches":0},{"width":3,"rows":1000000,"carry":499500,"forwardVisits":3000000,"backwardVisits":1110000,"mismatches":0}],"scaled":{"rawShapes":320,"rawPairs":102400,"zeroSpan":25,"scaleExceedsSpan":81,"leadingZeroPairs":18198,"fractionalPairs":90198,"noncanonicalTrailingZeroPairs":12978,"rows":102294,"carry":20790,"forwardVisits":273870,"backwardVisits":113688,"mismatches":0},"deterministic":[{"name":"top-kill-low-generate","span":2,"scale":0,"path":"boundary","rows":1,"carry":0,"forwardVisits":2,"backwardVisits":1,"mismatches":0},{"name":"top-generate-low-kill","span":2,"scale":0,"path":"boundary","rows":1,"carry":1,"forwardVisits":2,"backwardVisits":1,"mismatches":0},{"name":"high-propagates-low-generates","span":2,"scale":0,"path":"boundary","rows":1,"carry":1,"forwardVisits":2,"backwardVisits":2,"mismatches":0},{"name":"all-propagate","span":2,"scale":0,"path":"boundary","rows":1,"carry":0,"forwardVisits":2,"backwardVisits":2,"mismatches":0},{"name":"all-nine-zero","span":2,"scale":0,"path":"boundary","rows":1,"carry":0,"forwardVisits":2,"backwardVisits":2,"mismatches":0},{"name":"fractional-precanonical-limit","span":2,"scale":1,"path":"boundary","rows":1,"carry":1,"forwardVisits":2,"backwardVisits":2,"mismatches":0},{"name":"fractional-kill-low-generates","span":2,"scale":1,"path":"boundary","rows":1,"carry":0,"forwardVisits":2,"backwardVisits":1,"mismatches":0},{"name":"mixed-scale","span":2,"scale":2,"path":"boundary","rows":1,"carry":1,"forwardVisits":2,"backwardVisits":1,"mismatches":0},{"name":"zero-span","span":0,"scale":0,"path":"zero","rows":0,"carry":0,"forwardVisits":0,"backwardVisits":0,"mismatches":0},{"name":"top-kill-4096","span":4096,"scale":0,"path":"boundary","rows":1,"carry":0,"forwardVisits":4096,"backwardVisits":1,"mismatches":0},{"name":"top-generate-4096","span":4096,"scale":0,"path":"boundary","rows":1,"carry":1,"forwardVisits":4096,"backwardVisits":1,"mismatches":0},{"name":"carry-chain-4096","span":4096,"scale":0,"path":"boundary","rows":1,"carry":1,"forwardVisits":4096,"backwardVisits":4096,"mismatches":0},{"name":"all-propagate-4096","span":4096,"scale":0,"path":"boundary","rows":1,"carry":0,"forwardVisits":4096,"backwardVisits":4096,"mismatches":0},{"name":"fractional-carry-chain-4096","span":4096,"scale":4095,"path":"boundary","rows":1,"carry":1,"forwardVisits":4096,"backwardVisits":4096,"mismatches":0},{"name":"top-kill-16384","span":16384,"scale":0,"path":"boundary","rows":1,"carry":0,"forwardVisits":16384,"backwardVisits":1,"mismatches":0},{"name":"top-generate-16384","span":16384,"scale":0,"path":"boundary","rows":1,"carry":1,"forwardVisits":16384,"backwardVisits":1,"mismatches":0},{"name":"carry-chain-16384","span":16384,"scale":0,"path":"boundary","rows":1,"carry":1,"forwardVisits":16384,"backwardVisits":16384,"mismatches":0},{"name":"all-propagate-16384","span":16384,"scale":0,"path":"boundary","rows":1,"carry":0,"forwardVisits":16384,"backwardVisits":16384,"mismatches":0},{"name":"fractional-carry-chain-16384","span":16384,"scale":16383,"path":"boundary","rows":1,"carry":1,"forwardVisits":16384,"backwardVisits":16384,"mismatches":0}]}
```

## Native proof next, only with legitimate current strict compiler access
1. Independent review of this source and proof, then preserve the exact baseline and single-function candidate on a research-only branch. Keep original strict bootstrap, source closure/authority and other gates unchanged. Existing official full native HOLD/purity issue must not be bypassed; if strict prerequisites remain red, do not run a substitute compiler or claim acceptance. No native access, build, source activation or publication in this receipt.
2. Existing public decimal test fixture `zag-poc/tests/decimal/main.syl` 8,882 bytes SHA-256 62f893c4df790571ac27b51afbc97cddac29cb09d1e29ece393e895dbfbfd0da blob 4b90203e22ce68b7c23e66e17485e11f7740c167 covers exact mixed sign/scale, canonicalization, pre-existing 9.99 cap refusal, 4,095/4,096 digit carry and live allocator bytes; the separate decimal/double_free.syl fixture covers double-free refusal. Existing `zag-poc/tests/run_decimal.sh` 3,014 bytes SHA-256 5e390341e4e0eda60662ee68434bdbc5b22cca1fe6dea4c0ae4438e844aa16e1 blob d390506e6d2292d26bb417e0492f8918f9e2e94f uses the ordinary installed-layout std import, edition 2027, native ordinary+checked paths and exact output/empty stderr/exit, then existing strict double-free refusal. It includes diagnostic flags and does not substitute for full strict compiler gates. Preserve all original probes/ownership cleanup. Add independent directed fixtures enumerated above to prove both the decisive and all-propagator branches, canonical result or exact existing refused status with format surface and no leaked allocator bytes. Preserve cap/invalid propagation/zero alignment, and include both valid public cap 4,096 and real compiler expanded 16,384 policy using original `zag-poc/tests/run_decimal_digits.sh` 6,528 bytes SHA-256 4ae23a3c7320624081e94c2a651e0d9082aa8b2f5a80e547324e9795cdb6dc0e blob 5a2fa7db571f25e3be10c099689c08590691127f, including original exact diagnostic, cache, strict refusal and ordinary budgets. No changes to diagnostic scope or resource guards. Baseline and candidate both undergo identical full gates and exact fixture observation across available native x86/ARM; no inferred speed from passing.
3. Later establish fair C17 and C++20 optimized controls with identical byte-digit layout, exact status and capacity semantics, same aligned coefficients/scale and public/cap corpus, equivalent forward and backward witnesses (do not handicap C/C++ with only the slower forward algorithm). Compare output/status, branch structural instruction and column counts on the admitted function as well as full operation including parse, actual result computation, allocator behavior, and compiler own-source constant-expression workload. Use pinned toolchain and ordinary optimized comparable flags; no approximation, changed precision, workload removal, omitted failure cases, or test tuning. Separate correctness from performance. Only after actual matched results, compare repeated interleaved runs, full carry-chain worst case, near-cap nonboundary no-regression, distribution of actual cap-bound compiler expressions, peak allocation and exact outcomes. Accept as default only if the user's protected performance-first then efficiency criteria hold; a model count or isolated microbenchmark is insufficient.
