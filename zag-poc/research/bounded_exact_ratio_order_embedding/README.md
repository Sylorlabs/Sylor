# Archimedes bounded exact ratios — immutable-region order embedding

**Independent mathematical research, native/integration/default/performance HOLD.** Source pin actual Sylorlabs/Sylor codex/sylor-2027 64de4055cfbc2a9d0f6e17cc2b1a1091047be6cd, tree 8f473da928cc589020a3b22ffc533e8c26009e32, sole parent d8bd2e4a42d970693d7af8d3fcd7becc81191fff, complete untruncated tree 4,138 entries. No source/repository edits, compiler/target execution, native timing, access workaround or automatic activation. Distinct from earlier exact decimal carry, constant rational folding/cross-cancellation, shared denominator arithmetic, single direct comparator wide multiply/CF/limbs and divider/remainder reuse. Finite rational spacing is established elementary number theory; this is a newly scoped possible reusable compiler **comparison representation**, not a claim of inventing mathematics.

## Why this is a real source-derived research question, not a duplicate comparison
* Actual earlier bounded comparison README blob d6dde669a5598c5ad70182a25ba0cbaaa3e78791, 11,874 bytes SHA 5c5bf6029a5bdbc0b89f217cdcebe876b1f5c1cce6c25a784b4546ddf17d61cd describes exact signed-word compare by sign/zero, equal positive denominator or numerator, two cross products (including 128-bit wide), continued fraction or limbs; it already avoids GCD and float comparison. The adjacent ordinary native study has genuine source/provenance and previous native results. No reason to reinvent those algorithms.
* At actual `zag-poc/tools/archimedes-study/research/exact-fraction-representation/bounded-comparison/ordinary-native/fixture/main.syl`, blob 9ebff4279621226dfcd9d690e7fb5d6f88ec7da5, 5,133 bytes SHA 1a3d4c4f1d67a511cf300183ea9d0383d6b9b577002fb54526462fc0899ee1af, L72–95 compare_fraction has actual zero-denominator sentinel2, signed sign/magnitude helpers, common denominator, common numerator, narrow two unsigned products and general CF/limb. L118–165 has actual bounded stable insertion sort of input [n,d,ID,unused], up to512, reads original rows, validates all denominators before allocation (any zero => exit5, no IDs), compares original ratio pairs repeatedly at L150, moves only index order and prints exact count and stable ordered IDs. This is an immutable read-only region and a concrete existing consumer with repeated work, not an unverified arbitrary comparator rewrite. It is ordinary typed manual-pair code, not active automatic inferred-fraction language support.
* Exact source evidence `.../ordinary-native/native_oracle.py` blob 1d1c43c56c00ec3856b64e82be84bbf70100ee89, 6,151 bytes SHA 04113395cf3b07c19a9a231282e65894600e823f188cba44d36801ca88ad76cb, L35–59 application-shaped generator: clock group uses signed numerators ±5000 with denominators44100/48000/96000/192000 or unreduced half; ledger same positive 10,000 denominator; near-limit large signed components and negative denominator; all-equal unreduced ratios. L61 onward exact Fraction oracle and same stable order plan. The actual clock, ledger and all-equal rows are inside the proposed bound by source; near-limit has out-of-domain rows and entire group must retain existing exact fallback. Prior `.../ordinary-native/NATIVE-STATUS.md` blob b4aebc9de1c797225dcdb2b67e1a26e0903690c0, 9,333 bytes SHA c95ee8a00684f5d9ea614d792df5a98ec6c1f31a7f7d68cc810c5813845c2a23 records actual stable sort 256 clock records/15,327 comparison calls (6,870 narrow pairs from its independent algorithm model), ledger16,517, near-limit15,423, all equal255. These are *prior* verified native/source-derived counts, not runs performed here. Actual old C/C++ same-plan control is `.../ordinary-native/sort_control.c` blob0405e6a16dfb753516b1d06ecfb5c74e58d19b34, 999 bytes SHA cd85606e54b8c4f356b2e381b04e108eb06242d3ab2124510bf78f08d4cf8b81; it uses signed-domain authoritative CF/limb comparator and stable insertion, not yet our key.
* Actual language gate is not ready to assume a fraction type: `selfhost/typed.syl` blob a541476efef1d759069cc8b29e371f9b3126d787, 546,379 bytes SHA 2536b161693f4b90a26bdea9d3db8b5524077b7dd6d2b073657469cf5c5d2d52, L559–567 ZTBind/Expr no general rational identity, L2554–2601 existing arithmetic chooses left type and comparator bool. Exact rational constant design already HOLD source-owner adoption (README blob27b66504b70629d79923dc1e382dfc723bb84ba7, L14 onward). Do not reinterpret current integer division, float, casts, effect/exception, exact decimal gate or any source AST on this numerical proof alone. First use explicit ordinary typed pair fixture with real analyzer and no default change. Future compiler needs existing owner/identity proof plus comparator-region eligibility, not string recognition or a new authority to promote ratios.

## Exact order-only mapping, no rounded arithmetic result

First narrow fixed profile: d≠0, original signed i64 n,d; **validate before abs** that both -B≤n,d≤B, B=2^21=2,097,152; after safe magnitude conversion require A=|n|≤D=|d|. This includes zero, negative denominators, both signs, ±1 and unreduced equivalent proper fractions. Otherwise preserve exact original ratio fallback; malformed/zero denominator preserves original invalid status and original input/error order. No overflow or sign reinterpretation. No INT64_MIN negation: it is rejected by the signed bound before any magnitude conversion, delegated to original safe comparator. Whole-region validation of the existing original zero-denominator gate precedes new allocation/admission; if any invalid, same status5/no new output as old sort. If valid but any unsupported bound, do not compute partial keys or mix plans, delegate entire same stable sort to its prior authoritative exact comparator. Do not confuse fallback with a new refusal of valid mathematics.

Take Q=B²=2^42=4,398,046,511,104, same fixed profile for every admitted value in that region. If A=0, key=0. If A=D, key=sign(n/d)·Q directly, with **no multiply**. Otherwise use explicit unsigned word product A·Q (or exact unsigned shift left42 after guard) then integer quotient by D, K=sign(n/d)·floor(A·Q/D). Proper interior A≤B−1, so maximum product (B−1)Q=9,223,367,638,808,264,704 <2^63; mathematical endpoint BQ=2^63 fits u64 but not signed i64 and is deliberately never multiplied. Quotient≤Q, cast to signed i64 safely then apply sign; no negative floor ambiguity. All nonzero admitted proper magnitudes have key at least B; zero remains distinct and compare across signs is correct.

Proof: for distinct nonnegative rational magnitudes A/D and C/E with D,E≤B, |AE−CD| is a nonzero integer ≥1. Therefore |A/D−C/E|≥1/(DE)≥1/B²=1/Q. On multiplying by Q, they differ by at least one; their floors differ in the same strict order. Equal mathematical ratios have identical scaled quotient floors even if unreduced. Sign reverses magnitude ordering for negatives; zero key is separate; comparison of two signed keys returns exactly the order/equality of original valid rational values under this profile. This is a sufficient bound, not the necessary smallest possible Q; do not assert every smaller Q fails. Although the proof uses floor to construct a private order label, **the exact mathematical value is never approximated or replaced**. No arithmetic from key, no cast/rounding result, no print/serialized/hashed/FFI/numeric identity or public ABI, even when the label is injective inside its admitted order domain.

The reusable idea: evaluate keys once only for a proven immutable, owned region with repeated relational observations (first example stable sort; perhaps repeated range queries after separate proof). Then each comparator only compares scalar signed keys, retaining actual original values and identity. Same exact scale/bound/version/owner and input value generation for all keys. Key table region-local, no ambient cache or cross-thread retention. Need proof of stable actual evaluated values, not source spelling: no escaped mutable alias, external mutation, opaque effect, custom comparator, outside workspace or scope, stale generation, mixed profile, effectful reread, exceptions or reorder. Do not sort user data differently or alter stable equality: same existing insertion rule `if(rel<=0) break`, same original IDs and no arbitrary tiebreak on distinct stored representations. If proof fails, read and compare original mathematical values using existing exact path, not keys. If allocation of a new key table is not independently permitted under existing resource/error contract, HOLD instead of adding an allocation-refusal policy or treating failed memory as a reason to silently lose precision.

## Actual ordinary backend building blocks, not authority
Actual `selfhost/native/ncodegen.syl` blob a176bb7e925302a13c2841138d3615a11028f22e SHA 4dc63e14aef94246da2e150648cf03a9c40b29bbca0362a7cf6455bde6a3bb5a L2740–2751 primitive unsigned type helper, L3139–3157 normal evaluation order and signed/typed unsigned comparison, L3158–3174 edition-2027 unsigned division including original zero guard. Actual `selfhost/native/acodegen.syl` blob db54a49e5e47ffb817eb849e9faf27d185fb0a3f SHA 3d26917b3c0dd4b21a155b3424bb57ee4349094c296da53e1c4610e43e424293 L2887–2913 typed word identity, normal evaluation, UDIV/MSUB or signed path. These establish candidate primitive operations in source, not actual native verification of this exact key. Prior ordinary comparator fixture did verify unsigned signed-domain behavior on x86 at its historical actual compiler pin only. Both operands, literal shift/divisor and final i64 compare must be explicit proved types. No new sign/truncation semantics or changed zero trap.

## Observed bounded model and work accounting
Model body below was run as ordinary deterministic JavaScript BigInt in the assistant's tool, final exact body 8,506 UTF-8 bytes SHA 4b2a4b92a0324d586a72d5d89beeca73bfbec42b1b1a32e9fbb2b379adc926ba, output compact JSON 5,507 bytes SHA b1277aa1bc351742edf7a1f57596bb4e6035db3619e3549edbeb19fa58a0a578 (no final LF inside either fence). No native/compiler/program execution, IO or dependencies. Independent order oracle normalizes denominator sign on unbounded BigInt and compares exact cross products (no key algorithm); stable output independently compares exact BigInt ratios then original position. Pair configurations counted, not unique rational values or population samples.

| Small bound B | Signed input representations | Ordered pairs | Exact equalities | Mismatch vs oracle |
|---:|---:|---:|---:|---:|
| 1 | 6 | 36 | 12 | 0 |
| 2 | 16 | 256 | 56 | 0 |
| 4 | 48 | 2,304 | 256 | 0 |
| 8 | 160 | 25,600 | 1,152 | 0 |
| 16 | 576 | 331,776 | 5,376 | 0 |

Total exhaustive small 359,972 pairs, 6,852 equalities. Production profile 21 directed boundary representations ×21 =441 pairs/53 equalities, and seeded 4,096 production-domain random representations/16,384 sampled ordered pairs/10 equalities. Combined **376,797 pair order/equality configurations, zero mismatch**. Signed zero, opposite-sign denominator, equivalent unreduced negatives, near-one boundary, both ±unity; random seed 0x6a09e667 and deterministic xorshift32, not an actual production distribution or the older Python Random input dataset.

Nine independent new same-plan stable-sort groups, 1,561 output IDs and 80,105 same comparison steps in old/new model, all matched exact oracle. Old branch count follows actual source's cheap sign/zero/common-D/common-N precedence, then two narrow products; no broad claim every old comparator requires a product. New setup counts exclude original/extra admission, input/sign checks, memory allocation, key access/movement or code generation. Candidate carries an additional 8-byte signed key per row (2,048 bytes for256) if using a separate private table; never overwrite unused input data. Original also validates all d≠0 before allocation. The model repeats all-group signed-range/domain preflight plus local defensive key admission per row; those checks are not charged as divisions or products. Candidate has one sign/magnitude setup per row and direct zero/unity branches; one scaled product/shift and one division for each proper nonzero interior. Per comparison no new product/division; comparisons and data movement remain. Old and candidate counts are symbolic operations, not instruction counts, native time, energy, or proof of outperforming optimized C/C++.

| New generated group | Comparisons (both) | Old narrow cross-products | Candidate setup divisions/scaled products | Equal adjacent ties preserved |
|---|---:|---:|---:|---:|
| Clock-shaped | 15,436 | 13,658 | 256 | 63 |
| Same-unit ledger | 16,304 | 0 | 253 | 158 |
| Near bound mixed | 15,105 | 15,936 | 256 | 0 |
| Already sorted clock | 255 | 328 | 256 | 63 |
| Reverse distinct | 32,640 | 65,018 | 256 | 0 |
| All equal unreduced | 255 | 510 | 256 | 255 |
| Single use same numerator | 1 | 0 | 2 | 0 |
| Single use narrow distinct | 1 | 2 | 2 | 0 |
| Sign/unity/zero controls | 108 | 54 | 12 | 11 |

Combined old 95,506 cross products vs candidate1,549 setup divisions and same count scaled products across this arbitrary mixed fixture collection; not a way to claim speed. The constructive possibility is amortizing expensive repeated operations in suitable regions. Same-unit, already sorted, all equal and single-use cohorts are likely losses; keep explicit cheap old paths and compare end-to-end costs. Do not sum unequal operations into a purported speedup. Integer multiply often much cheaper than division; memory traffic may erase any gain. Compare actual C/C++ keyed as well as prior optimized comparator. A static producer/consumer proof of repeated stable exact observations is necessary; profitable automatic selection remains unproven even for the reversed group.

Negative controls:
* Inadequate scale Q/2 (not a claim about every smaller scale): 1/B < 1/(B−1), both smaller-scale keys1,048,576; full Q keys2,097,152 and2,097,153. Exact difference observable.
* Outside bound, 1/(2B) < 1/(2B−1) but full-Q unguarded keys both1,048,576. Guard refuses both before computation. B+1 also held by the proof boundary, not claimed a collision there.
* Mixed profiles: equal 1/2 has keys2,199,023,255,552 and4,398,046,511,104 at Q and2Q; mixing 1/2 at Q against 1/3 at2Q even reverses exact ordering. Must never compare mismatched profile/version/owner.
* Stale mutation: 1/3 < 1/2; change first to2/3, true order now >, stale keys still <. Model is a counterexample, not an owner/alias proof. Refuse mutation/escape and use actual original values when identity uncertain.
* Nine unsupported/invalid whole-group controls: d=B+1, 2B collision pair, MIN numerator, MIN denominator, MAX numerator, improper5/4, one admitted plus one out-of-domain, earlier unsupported row then d=0, 0/0. Valid unsupported produces no keys and mathematical observation of unchanged exact stable fallback; d=0 produces no keys/no IDs, preserves source status5. Do not claim this model executed original fallback or runtime validation. Direct all signed-bound checks occur before abs; all zero checks across whole group before deciding fallback, so an earlier unsupported row cannot hide later invalid denominator. Existing original malformed file/count checks are unchanged, not modeled as new arithmetic.

Reproduce exact mathematical result via `const result = new Function(body)(); console.log(JSON.stringify(result));` using body below. Code and output bytes omit one fence-delimiting final LF.

```js
// Deterministic mathematical model of a private order-only key for bounded ratios.
// Does not execute Sylor, allocate application records, or test a native compiler.
const B=1n<<21n, Q=B*B, MIN=-(1n<<63n), MAX=(1n<<63n)-1n;
const cmp=(a,b)=>a<b?-1:a>b?1:0;
const sign=(n,d)=>n===0n?0:(n<0n)!==(d<0n)?-1:1;
const norm=(n,d)=>d<0n?[-n,-d]:[n,d];
function reference(a,b) {
 if(a.d===0n||b.d===0n)return 2;
 const [n,d]=norm(a.n,a.d),[m,e]=norm(b.n,b.d);
 return cmp(n*e,m*d);
}
function admit(row, bound) {
 // Signed checks BEFORE any sign-changing magnitude conversion.
 if(row.d===0n)return "invalid";
 if(row.n< -bound||row.n>bound||row.d< -bound||row.d>bound)return "fallback";
 const a=row.n<0n?-row.n:row.n,d=row.d<0n?-row.d:row.d;
 return a<=d?"admit":"fallback";
}
function key(row,bound=B,scale=Q,counts=null) {
 if(admit(row,bound)!=="admit")throw Error("key called outside admitted domain");
 const a=row.n<0n?-row.n:row.n,d=row.d<0n?-row.d:row.d,s=sign(row.n,row.d);
 if(counts) { counts.rows++; counts.signNormalizations++; }
 if(a===0n){if(counts)counts.zero++;return 0n;}
 if(a===d){if(counts)counts.unity++;return BigInt(s)*scale;}
 if(counts){counts.divisions++;counts.scaledProducts++;}
 const product=a*scale;
 if(product>(1n<<64n)-1n)throw Error("unbounded product");
 return BigInt(s)*(product/d);
}
function oldNarrow(a,b,counts) {
 counts.comparisons++;
 const s=sign(a.n,a.d),t=sign(b.n,b.d);counts.signEvaluations+=2;
 if(s!==t){counts.sign++;return cmp(s,t);}
 if(s===0){counts.zero++;return 0;}
 const A=a.n<0n?-a.n:a.n,D=a.d<0n?-a.d:a.d,
 C=b.n<0n?-b.n:b.n,E=b.d<0n?-b.d:b.d;
 counts.magnitudeEvaluations+=4;
 if(D===E){counts.commonD++;return s*cmp(A,C);}
 if(A===C){counts.commonN++;return s*cmp(E,D);}
 if((A|D|C|E)>4294967295n)throw Error("model called narrow outside tier");
 counts.narrow++;counts.crossProducts+=2;return s*cmp(A*E,C*D);
}
function oldStats(){return {comparisons:0,signEvaluations:0,magnitudeEvaluations:0,sign:0,zero:0,commonD:0,commonN:0,narrow:0,crossProducts:0};}
function newStats(){return {rows:0,signNormalizations:0,zero:0,unity:0,divisions:0,scaledProducts:0,comparisons:0};}
function stable(rows,compare) {
 let p=rows.map((_,i)=>i);
 for(let i=1;i<p.length;i++){const k=p[i];let j=i;
 while(j>0){const v=p[j-1];if(compare(v,k)<=0)break;p[j]=v;j--;}
 p[j]=k;}
 return p;
}
function row(n,d,id){return{n:BigInt(n),d:BigInt(d),id};}
function eqIds(a,b){return a.length===b.length&&a.every((v,i)=>v===b[i]);}
function checkGroup(rows) {
 const bad=rows.some(r=>r.d===0n);
 if(bad)return {admission:"invalid",keyRows:0,oldSortStatus:5,ids:[]};
 if(rows.some(r=>admit(r,B)!=="admit")){
  // Exact mathematical *observation* of the unchanged fallback; no key is computed.
  // The current native CF/limb comparator remains authoritative, not this oracle.
  const order=stable(rows,(i,j)=>reference(rows[i],rows[j]));
  const independent=rows.map((_,i)=>i).sort((i,j)=>reference(rows[i],rows[j])||i-j);
  if(!eqIds(order,independent))throw Error("fallback stable mismatch");
  return{admission:"fallback",keyRows:0,delegatedExisting:true,oldSortStatus:0,ids:order.map(i=>rows[i].id)};
 }
 const os=oldStats(),ns=newStats(),kk=rows.map(r=>key(r,B,Q,ns));
 const ordinary=stable(rows,(i,j)=>{const x=oldNarrow(rows[i],rows[j],os);if(x!==reference(rows[i],rows[j]))throw Error("old mismatch");return x;});
 const revised=stable(rows,(i,j)=>{ns.comparisons++;const x=cmp(kk[i],kk[j]);if(x!==reference(rows[i],rows[j]))throw Error("key mismatch");return x;});
 const independent=rows.map((_,i)=>i).sort((i,j)=>reference(rows[i],rows[j])||i-j);
 if(!eqIds(ordinary,independent)||!eqIds(revised,independent))throw Error("stable result mismatch");
 if(os.comparisons!==ns.comparisons)throw Error("different comparison count");
 let equalNeighborCount=0;
 for(let i=1;i<independent.length;i++)if(reference(rows[independent[i-1]],rows[independent[i]])===0)equalNeighborCount++;
 // Scratch bytes shown as a distinct proposed key table, never overwritten user data.
 return{admission:"admit",rows:rows.length,stableIdObservations:rows.length,equalNeighborCount,old:os,candidate:ns,additionalKeyTableBytes:8*rows.length};
}
const small=[];
for(let bits of [0,1,2,3,4]){
 const bound=1n<<BigInt(bits),scale=bound*bound,rows=[];
 for(let d=-bound;d<=bound;d++){if(d===0n)continue;for(let n=-bound;n<=bound;n++){
  const r=row(n,d,rows.length);if(admit(r,bound)==="admit")rows.push(r);
 }}
 const keys=rows.map(r=>key(r,bound,scale));
 let pairs=0,equalities=0,mismatch=0;
 for(let i=0;i<rows.length;i++)for(let j=0;j<rows.length;j++){
  const x=reference(rows[i],rows[j]),y=cmp(keys[i],keys[j]);pairs++;if(x===0)equalities++;if(x!==y)mismatch++;
 }
 small.push({bound:Number(bound),rows:rows.length,pairs,equalities,mismatch});
}
let state=0x6a09e667;
function next(){state^=state<<13;state^=state>>>17;state^=state<<5;return state>>>0;}
const random=[];
for(let i=0;i<4096;i++){
 const D=1+next()%Number(B),A=next()%(D+1);
 random.push(row((next()&1)?A:-A,(next()&1)?D:-D,i));
}
const boundary=[
 row(0,1,0),row(0,-B,1),row(1,B,2),row(1,B-1n,3),
 row(-1,B,4),row(1,-B,5),row(-1,-B,6),row(B,B,7),row(-B,-B,8),
 row(-B,B,9),row(B,-B,10),row(B-1n,B,11),row(B-2n,B-1n,12),
 row(1,2,13),row(2,4,14),row(-2,-4,15),row(-2,4,16),row(2,-4,17),
 row(1,1,18),row(-1,-1,19),row(-1,1,20)
];
let pairedBoundary=0,boundaryEqualities=0,boundaryMismatch=0;
for(let a of boundary)for(let b of boundary){
 let r=reference(a,b);pairedBoundary++;if(r===0)boundaryEqualities++;
 if(r!==cmp(key(a),key(b)))boundaryMismatch++;
}
let randomPairs=0,randomEqualities=0,randomMismatch=0;
for(let i=0;i<16384;i++){
 const a=random[next()%random.length],b=random[next()%random.length],r=reference(a,b);
 randomPairs++;if(r===0)randomEqualities++;
 if(r!==cmp(key(a),key(b)))randomMismatch++;
}
const clock=[],ledger=[],near=[],equal=[],reverse=[];
for(let i=0;i<256;i++){
 if(i%4===0){const k=1+i%7;clock.push(row(50*k,100*k,i*13+5));}
 else {const d=[44100,48000,96000,192000][next()%4],n=next()%10001-5000;clock.push(row(n,d,i*13+5));}
 ledger.push(row(next()%101-50,10000,i*13+5));
 const D=Number(B)-next()%4096,A=D-1-next()%Math.min(D,1024);
 near.push(row((next()&1)?A:-A,(next()&1)?D:-D,i*13+5));
 const k=i+1;equal.push(i%2?row(k,3*k,i*13+5):row(-k,-3*k,i*13+5));
 reverse.push(row(i+1,Number(B)-(i%127),i*13+5));
}
const ordered=clock.map((_,i)=>i).sort((i,j)=>reference(clock[i],clock[j])||i-j).map(i=>clock[i]);
const revOrdered=reverse.map((_,i)=>i).sort((i,j)=>reference(reverse[i],reverse[j])||i-j).reverse().map(i=>reverse[i]);
const groups={
 clockShaped:checkGroup(clock),sameUnitLedger:checkGroup(ledger),nearBoundMixed:checkGroup(near),
 alreadySortedClock:checkGroup(ordered),reverseDistinct:checkGroup(revOrdered),allEqualUnreduced:checkGroup(equal),
 singleUseSameNumerator:checkGroup([row(1,3,1),row(1,2,2)]),singleUseNarrow:checkGroup([row(2,3,1),row(3,5,2)]),signUnityZero:checkGroup(boundary)
};
const fallback=[
 [row(1,B+1n,1)], [row(1,2n*B,1),row(1,2n*B-1n,2)], [row(MIN,1,1)], [row(1,MIN,1)], [row(MAX,1,1)],
 [row(5,4,1)], [row(1,3,1),row(1,B+1n,2)], [row(1,B+1n,1),row(1,0,2)], [row(0,0,1)]
].map(checkGroup);
const lowScalePair=[row(1,B,1),row(1,B-1n,2)];
const tooLargePair=[row(1,2n*B,1),row(1,2n*B-1n,2)];
const negatives={
 lowScalePair:{reference:reference(...lowScalePair),halfScaleKeys:lowScalePair.map(r=>key(r,B,Q/2n).toString()),correctKeys:lowScalePair.map(r=>key(r).toString())},
 outOfBoundPair:{reference:reference(...tooLargePair),wouldCollideIfGuardOmitted:tooLargePair.map(r=>(r.n*Q/r.d).toString()),admission:tooLargePair.map(r=>admit(r,B))},
 mixedProfile:{reference:reference(row(1,2,1),row(1,2,2)),wouldDifferIfMixed:[key(row(1,2,1),B,Q).toString(),key(row(1,2,2),B,Q*2n).toString()],reversalReference:reference(row(1,2,1),row(1,3,2)),wrongMixedOrder:cmp(key(row(1,2,1),B,Q),key(row(1,3,2),B,Q*2n))},
 mutatedValue:{beforeReference:reference(row(1,3,1),row(1,2,2)),afterReference:reference(row(2,3,1),row(1,2,2)),staleKeyOrder:cmp(key(row(1,3,1)),key(row(1,2,2)))}
};
if(small.some(r=>r.mismatch)||boundaryMismatch||randomMismatch)throw Error("ordering mismatch");
return{B:B.toString(),Q:Q.toString(),maxMathematicalProduct:(B*Q).toString(),maxInteriorProduct:((B-1n)*Q).toString(),seed:"0x6a09e667",small,boundary:{rows:boundary.length,pairs:pairedBoundary,equalities:boundaryEqualities,mismatch:boundaryMismatch},random:{rows:random.length,pairs:randomPairs,equalities:randomEqualities,mismatch:randomMismatch},groups,fallback,negatives};
```

```json
{"B":"2097152","Q":"4398046511104","maxMathematicalProduct":"9223372036854775808","maxInteriorProduct":"9223367638808264704","seed":"0x6a09e667","small":[{"bound":1,"rows":6,"pairs":36,"equalities":12,"mismatch":0},{"bound":2,"rows":16,"pairs":256,"equalities":56,"mismatch":0},{"bound":4,"rows":48,"pairs":2304,"equalities":256,"mismatch":0},{"bound":8,"rows":160,"pairs":25600,"equalities":1152,"mismatch":0},{"bound":16,"rows":576,"pairs":331776,"equalities":5376,"mismatch":0}],"boundary":{"rows":21,"pairs":441,"equalities":53,"mismatch":0},"random":{"rows":4096,"pairs":16384,"equalities":10,"mismatch":0},"groups":{"clockShaped":{"admission":"admit","rows":256,"stableIdObservations":256,"equalNeighborCount":63,"old":{"comparisons":15436,"signEvaluations":30872,"magnitudeEvaluations":32400,"sign":7336,"zero":0,"commonD":1271,"commonN":0,"narrow":6829,"crossProducts":13658},"candidate":{"rows":256,"signNormalizations":256,"zero":0,"unity":0,"divisions":256,"scaledProducts":256,"comparisons":15436},"additionalKeyTableBytes":2048},"sameUnitLedger":{"admission":"admit","rows":256,"stableIdObservations":256,"equalNeighborCount":158,"old":{"comparisons":16304,"signEvaluations":32608,"magnitudeEvaluations":32060,"sign":8287,"zero":2,"commonD":8015,"commonN":0,"narrow":0,"crossProducts":0},"candidate":{"rows":256,"signNormalizations":256,"zero":3,"unity":0,"divisions":253,"scaledProducts":253,"comparisons":16304},"additionalKeyTableBytes":2048},"nearBoundMixed":{"admission":"admit","rows":256,"stableIdObservations":256,"equalNeighborCount":0,"old":{"comparisons":15105,"signEvaluations":30210,"magnitudeEvaluations":31888,"sign":7133,"zero":0,"commonD":1,"commonN":3,"narrow":7968,"crossProducts":15936},"candidate":{"rows":256,"signNormalizations":256,"zero":0,"unity":0,"divisions":256,"scaledProducts":256,"comparisons":15105},"additionalKeyTableBytes":2048},"alreadySortedClock":{"admission":"admit","rows":256,"stableIdObservations":256,"equalNeighborCount":63,"old":{"comparisons":255,"signEvaluations":510,"magnitudeEvaluations":1016,"sign":1,"zero":0,"commonD":90,"commonN":0,"narrow":164,"crossProducts":328},"candidate":{"rows":256,"signNormalizations":256,"zero":0,"unity":0,"divisions":256,"scaledProducts":256,"comparisons":255},"additionalKeyTableBytes":2048},"reverseDistinct":{"admission":"admit","rows":256,"stableIdObservations":256,"equalNeighborCount":0,"old":{"comparisons":32640,"signEvaluations":65280,"magnitudeEvaluations":130560,"sign":0,"zero":0,"commonD":131,"commonN":0,"narrow":32509,"crossProducts":65018},"candidate":{"rows":256,"signNormalizations":256,"zero":0,"unity":0,"divisions":256,"scaledProducts":256,"comparisons":32640},"additionalKeyTableBytes":2048},"allEqualUnreduced":{"admission":"admit","rows":256,"stableIdObservations":256,"equalNeighborCount":255,"old":{"comparisons":255,"signEvaluations":510,"magnitudeEvaluations":1020,"sign":0,"zero":0,"commonD":0,"commonN":0,"narrow":255,"crossProducts":510},"candidate":{"rows":256,"signNormalizations":256,"zero":0,"unity":0,"divisions":256,"scaledProducts":256,"comparisons":255},"additionalKeyTableBytes":2048},"singleUseSameNumerator":{"admission":"admit","rows":2,"stableIdObservations":2,"equalNeighborCount":0,"old":{"comparisons":1,"signEvaluations":2,"magnitudeEvaluations":4,"sign":0,"zero":0,"commonD":0,"commonN":1,"narrow":0,"crossProducts":0},"candidate":{"rows":2,"signNormalizations":2,"zero":0,"unity":0,"divisions":2,"scaledProducts":2,"comparisons":1},"additionalKeyTableBytes":16},"singleUseNarrow":{"admission":"admit","rows":2,"stableIdObservations":2,"equalNeighborCount":0,"old":{"comparisons":1,"signEvaluations":2,"magnitudeEvaluations":4,"sign":0,"zero":0,"commonD":0,"commonN":0,"narrow":1,"crossProducts":2},"candidate":{"rows":2,"signNormalizations":2,"zero":0,"unity":0,"divisions":2,"scaledProducts":2,"comparisons":1},"additionalKeyTableBytes":16},"signUnityZero":{"admission":"admit","rows":21,"stableIdObservations":21,"equalNeighborCount":11,"old":{"comparisons":108,"signEvaluations":216,"magnitudeEvaluations":184,"sign":61,"zero":1,"commonD":14,"commonN":5,"narrow":27,"crossProducts":54},"candidate":{"rows":21,"signNormalizations":21,"zero":2,"unity":7,"divisions":12,"scaledProducts":12,"comparisons":108},"additionalKeyTableBytes":168}},"fallback":[{"admission":"fallback","keyRows":0,"delegatedExisting":true,"oldSortStatus":0,"ids":[1]},{"admission":"fallback","keyRows":0,"delegatedExisting":true,"oldSortStatus":0,"ids":[1,2]},{"admission":"fallback","keyRows":0,"delegatedExisting":true,"oldSortStatus":0,"ids":[1]},{"admission":"fallback","keyRows":0,"delegatedExisting":true,"oldSortStatus":0,"ids":[1]},{"admission":"fallback","keyRows":0,"delegatedExisting":true,"oldSortStatus":0,"ids":[1]},{"admission":"fallback","keyRows":0,"delegatedExisting":true,"oldSortStatus":0,"ids":[1]},{"admission":"fallback","keyRows":0,"delegatedExisting":true,"oldSortStatus":0,"ids":[2,1]},{"admission":"invalid","keyRows":0,"oldSortStatus":5,"ids":[]},{"admission":"invalid","keyRows":0,"oldSortStatus":5,"ids":[]}],"negatives":{"lowScalePair":{"reference":-1,"halfScaleKeys":["1048576","1048576"],"correctKeys":["2097152","2097153"]},"outOfBoundPair":{"reference":-1,"wouldCollideIfGuardOmitted":["1048576","1048576"],"admission":["fallback","fallback"]},"mixedProfile":{"reference":0,"wouldDifferIfMixed":["2199023255552","4398046511104"],"reversalReference":1,"wrongMixedOrder":-1},"mutatedValue":{"beforeReference":-1,"afterReference":1,"staleKeyOrder":-1}}}
```

## Native evidence plan, no activation until separate approval/ordinary access
1. Independent proof/source/model replay and review. This receipt alone does not add a rational category or allow a new optimizer pass. Existing exact rational constant owner work, strict compiler bootstrap/purity/semantic gates, target validation and actual source identity must hold; no special stripped checkout or prior denied path. Do not use historical binary as current compiler proof.
2. After legitimate current compiler source/build verified, first add an independent ordinary typed application fixture with explicit i64 raw values and u64 proper product/divisor, direct zero and unity endpoints, fixed profile, bounds checked before safe magnitude conversion, no changes to original comparator. Reuse actual original input admission and stable order/ID plan with a separately owned region-local key table (subject to actual existing memory allocation/cleanup contract). Compare exact old/current outputs, compare counts and status/zero errors for actual prior four datasets, new deterministic cohorts above, boundary/negative denominator/zero/MIN/large/improper/mixed-profile/fallback and mutation/alias counterexamples. Native owner/lifetime/no-permission-change proof required, ordinary complete strict x86/ARM/default/checked tests and original exception behavior. Explicit actual ineligible group must execute the prior whole-sort semantics, not fail just because key unavailable. Measure actual allocator bytes, bounds and proof costs, emitted compare/key instructions and overflow/ABI. No fixture code or source change here.
3. Fair optimized C17 and C++20 controls with same exact original signed pair input, same true sign/equality/zero/invalid and bound/fallback contract, same stable sort mechanics, old best appropriate comparator (proven common denominator/numerator/narrow, wide/limb/CF where appropriate) **and same exact key plan**. Protect raw equality and stable IDs; no comparing against naive cross-products-only, fractional binary rounding, weaker optimization or slower hand-coded C/C++. Include optimized sort alternatives as separate plan, don't infer advantage from choosing insertion sort. Compare interleaved repeated full timing only after output correctness, capturing entire preflight, setup, alloc, data movement, observer operations, sorting and cleanup. Protect single-use, sorted/all equal, shared-unit cheap path, fallback/out-of-domain, tiny sizes, original resource/error contract and peak memory. Performance-first then efficiency must not regress protected workloads. If the compiler cannot prove source ownership/reuse frequency or accurate break-even, keep the original exact comparator. No native run, measured speed, recursive improvement or default acceptance in this receipt.
