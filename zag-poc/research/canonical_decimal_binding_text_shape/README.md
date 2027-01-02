# Archimedes immutable canonical decimal binding text-shape certificate V2 (inert source model)

**Source-only mathematical proof; compiler integration, ownership authority, native execution and speed HOLD.** Actual current Sylorlabs/Sylor codex/sylor-2027 64de4055cfbc2a9d0f6e17cc2b1a1091047be6cd, tree 8f473da928cc589020a3b22ffc533e8c26009e32, direct parent d8bd2e4a42d970693d7af8d3fcd7becc81191fff, complete 4,138-entry untruncated tree. No source/repository modification, active/default semantic change, native compiler/test/build, permissions/SDK/purity workaround. Earlier actual research addresses final carry prepass at cap, aligned low-tail comparison, exponent coefficient transfer, rational closed-tree and observer/affine series, running mean, unsigned range prefix, ephemeral lexical name reuse. This is distinct cross-operation reuse of the already proven canonical text shape, without retaining an owned Decimal, replacing arithmetic, or adding a general expression cache.

V2 supersedes the prior exact 23,525-byte note SHA25f82ace632178ddced5057d9099b2da55c23d176c0e80093e90c7b93169b979. Independent review found one nonvacuity issue: the two false-owner fallback controls could pass when the seed parse, formatter or shape seal had already failed. The sole specimen change makes all three positive setup conditions mandatory before the negative reads and releases the owned values on each failed setup path. The remainder of the original specimen, all 13 case positions and the oracle are unchanged. No native fault injection is performed. Exact specimen old {"bytes":8499,"sha256":"13c31cf66bf783833635f2f30417d04db4b269fa90801aa661d7039955103972","gitBlob":"8dadc411a92d2888347c12c4c9c85fadacf20976"} -> new {"bytes":8739,"sha256":"51470a78b61c6d8d27f4a09646e3da67d394fb702866f31e6c91ce090684ef3c","gitBlob":"9473af4190a9f9806d3ba0d42dc9a5f5e33761b2"}; the changed block has a unique exact preimage and inverse recovery of all previous bytes.

## Exact actual source and opportunity

- zag-poc/selfhost/exact_decimal.syl blob2ed62ea079e4045a34f3d1f087383fabb17b7a0b L9–15 ExactDecimalBinding(name,text,slot) and reset releases text; L22–35 latest name/slot semantics unchanged. L213–244 actual exact expression evaluator: each ID L216–227 independently finds latest fact, strips synthesized trailing .0, invokes decimal_parse_capacity(text,limit,true); unary negation updates the fresh owned result; binary evaluates both children, merges and frees both. L259–278 predicates similarly evaluate both, compare, free. L281–299 exact_decimal_text formats canonical string, allocates n+2, appends .0 on scale0 so value category survives existing backend. Nonzero status/failed allocation returns empty.
- zag-poc/std/decimal.syl blobe7c9f8dca0116883b3bab46f558e043fe877aeb0 L8–18 Decimal owns little-endian coefficient digit bytes, length/scale/sign/status; L37–47 empty(malloc0) and release, L57–60 ordinary4096 vs expanded16384. L69–135 old parser order: invalid limit/effective text length→limit2, empty/invalid syntax→invalid1, written digits>limit→limit2, all zero→empty ok0/malloc0; then exact leading/trailing normalization, alloc exact canonical length, allocation failure→empty3, fill from source bytes. Format/format_size L282–319 yields canonical digits, sign, displayed leading zero as required, dot iff scale>0. L190–272 existing merge aligned width/scale/final carry/refusal untouched.
- zag-poc/selfhost/native/adecimal.syl blob113079391c64dcf68cb5834b5b5d5cdb096cde45 L12–24 native_decimal_text evaluates owned Decimal, formats owned canonical text, reports original status, frees Decimal. L114–129 unannotated admitted initialized let creates literal and pushes fact slot0; L149–160 assignment latest exact fact replaces text only after successful evaluation, releases previous text. L26–86 empty-fact call/short-circuit scopes; L136/146/169/178/185 resets ordinary barriers. Actual x86 ncodegen.syl bloba176bb7e925302a13c2841138d3615a11028f22e L8023–8038 and ARM acodegen.syl blobdb54a49e5e47ffb817eb849e9faf27d185fb0a3f L7696–7711 call same native_decimal_stmt and reset; synchronous existing lowering uses literal text before reset. Actual whole-function ad27_program may already transform eligible expressions earlier; proposal only concerns genuine remaining straight-line fact observations, not a guarantee every shown workload reaches this path. Other ExactDecimalBinding constructors ad27_flow L54/964 and ad27_script L150/1247 are not canonical slot0 text producers. Do not admit by slot number alone or alter other paths.
- Actual old test source run_x86_decimal.sh blob07b9dc6226da674b697deddd926accf89fb1f2de emits a straight-line let value=0.59; value=value+0.06-0.05; _zag_println(value) and expected exact 0.3,0.6. This has concrete fact creation, update, reuse; the script invokes --no-analyze, **do not execute or copy that bypass; future genuine strict gate only**. Actual lifecycle.syl blob66cf960c511e64bbf8ce1e67fc58584ed3f3971f protected same-name nested decimal shadow; original inferred bridge/rounding/mixed explicit integer/IEEE controls remain untouched.

## Exact representation and proof

For canonical successful Decimal, L=coefficient length, S=scale, sign∈{-1,0,+1}; nonzero L≥1, highest digit nonzero, and if S>0 lowest digit nonzero (fractional trailing zeros already removed). Integer trailing zeros retained. Canonical string as emitted by decimal_format has D=max(L,S+1) numeric digits for nonzero (leading displayed zero and virtual fractional zeros counted), optional negative sign and dot iff S>0. For zero canonical 0, L=S=sign=0 and D=1. exact_decimal_text appends .0 iff S=0; canonical S>0 has nonzero final fractional digit, so cannot end in .0. Old ID strip exactly removes two synthesized characters from scale0 including negative integer and zero. Effective text len E=D+signNegative+dotPresent (zero E=1); stored len F=E+2 iff S=0. Bounds fit signed i32.

Old ID reparse numeric admission is not merely coefficient length: first valid limit and effective textlen E≤limit+2, then canonical grammar valid by authentic producer, then written digits D≤limit. Critical input .00001 parse with limit5 succeeds (five source digits, coefficient1 scale5), generated canonical 0.00001 is D6, old ID reparse limit5 must refuse even though coefficient width1 and prior value valid. At limit6 accept exact same value. Likewise scale16384 with displayed leading zero exceeds expanded16384. Negative integer -99999.0 stored length8 strips to -99999 effective6, D5; old limit5 succeeds. Zero retains old zero-byte Decimal allocation. Public/expanded and invalid limit order unchanged.

On admitted canonical nonzero text, original parse first nonzero numeric position D−L; fractional trailing discarded count0 since canonical already removed those; sign/scale/leading and integer trailing zeros unchanged. It allocates exactly L bytes. For little-endian coefficient index k=0..L−1, digit is ASCII at index E−1−k−(S>0 && k≥S ?1:0), subtract48. Cross dot exactly once when integer digits present; stop before sign or virtual displayed leading zeros. Same old digits, length, scale, sign, status and fresh owned resource. No rounding or binary conversion. Nonzero allocation failure calls same decimal_empty(3), exact request sequence [L,0]; success [L], zero [0], limit [0]. These are per-read Decimal source allocation-request order facts and simulated outcomes, not actual allocator timing, physical consumption, or whole-compiler allocation scheduling.

Future bounded seam, no edits: private immutable scalar receipt (valid,L,S,sign,D,E,F) created from real owned Decimal and its exact successful canonical text inside native_decimal_text before original free. Store only on the actual native slot0 fact record, with no additional separately owned heap allocation, retained digit pointer or borrowed source lifetime; other constructors invalid/not admitted. The added scalar fields may enlarge an existing binding ArrayList element, storage and growth allocations. This is not a proof of unchanged whole-compiler heap pressure, allocation-failure schedule or resource cost. Only the modeled per-read Decimal request sequences are preserved; whole-compiler resource/performance and fault-ordinal gates remain necessary. Latest existing name/slot/owner semantics unchanged. Update text+shape in exact successful assignment, original text release and existing AST consumer lifetime unchanged. Reset discards receipt with owning text. Never infer by hash, raw pointer reuse, same spelling, slot number or length alone: actual source owner must prove immutable exact bytes until read. Same-name/length rebind, scope/reset/call barrier or unknown provenance invalidates/falls back to old parser. No supplied authority flag or cross-project/edition cache. Model verifies exact generated text once at seal; future authentic formatter-success proof may remove that independent verification only after ownership review. Conservative model charges one verification traversal; no universal benefit for single-use facts. On every eligible read, retain same old limits/status order and fresh allocation, copy same digits, original unary/merge/compare/resource ownership untouched. Do not eliminate allocation, share borrowed coefficient, change failure status or re-associate arithmetic. If complete actual ownership and tight source admission do not hold, do not integrate.

## Independent pure hosted mathematical oracle

Actual independent finite model: c=0..600, scales0..8, signs±, limit−1..12, capacities4096/16384, both allocation outcomes. Separate general ASCII reference parser (old strip/grammar/count/normalize/reverse copy) compared against direct shape index projection for full status/sign/scale/digits and modeled malloc request sequence. 605,808 cases; status0=169,380, status2=267,912, status3=168,516; zero mismatches. 28 additional directed comparisons for displayed zero at limit5/6, negative synthesized integer suffix, integer/fractional trailing zeros, maximum expanded 16384 integer, displayed leading-zero 16385 refusal, public4097 vs expanded4097 and fault outcomes. Zero exercised across signs/scales/limits. No actual native Decimal/parser, allocator fault, timing or real user data. In the inert source specimen, successful nonzero live values are asserted nonaliasing under the ordinary valid allocator/ownership premise. This is not a safe allocator fault-injection harness: a genuine invalid alias or ownership failure could also make ordinary cleanup unsafe, and a test failure alone would not isolate that cause. Any future injected fault/alias experiment requires a separately reviewed safe fixture and resource gates. Reproducible equivalent pure oracle {"bytes":2823,"sha256":"c74f79767026e3cc4d451a832aafeedceabe79b69429c324a7097b369b2de560","gitBlob":"22beb7a2bb8121b1e53a83278de4517c24d69864"}:

```js
function canon(c,s,sign) {
  if(!c)return {text:"0.0",length:0,scale:0,sign:0,d:1,eff:1};
  while(s>0&&c%10n===0n){c/=10n;s--;}
  const co=c.toString(),length=co.length,d=Math.max(length,s+1),pad=co.padStart(d,"0");
  const e=(sign<0?"-":"")+(s>0?pad.slice(0,-s)+"."+pad.slice(-s):pad);
  return {text:e+(s===0?".0":""),length,scale:s,sign,d,eff:e.length};
}
const empty=status=>({status,length:0,scale:0,sign:0,digits:[],alloc:[0]});
function old(text,limit,cap,fail) {
  if(text.length>=3&&text.endsWith(".0"))text=text.slice(0,-2);
  if(limit<1||limit>cap||text.length>limit+2)return empty(2);
  if(!text.length)return empty(1);
  let p=0,sign=1,count=0,scale=0,first=-1,last=-1,point=false;
  if(text[0]==="+"||text[0]==="-"){sign=text[0]==="-"?-1:1;p++;}
  for(;p<text.length;p++){
    const c=text[p];
    if(c==="."){if(point)return empty(1);point=true;}
    else{
      if(c<"0"||c>"9")return empty(1);
      if(c!=="0"){if(first<0)first=count;last=count;}
      count++;if(point)scale++;
    }
  }
  if(!count)return empty(1);
  if(count>limit)return empty(2);
  if(first<0)return empty(0);
  const trailing=Math.min(count-last-1,scale), length=count-first-trailing;
  if(fail)return {...empty(3),alloc:[length,0]};
  let digits=[],discard=trailing;
  for(let p=text.length-1;digits.length<length;p--){
    const c=text[p];if(c!=="."){if(discard>0)discard--;else digits.push(Number(c));}
  }
  return {status:0,length,scale:scale-trailing,sign,digits,alloc:[length]};
}
function via(c,limit,cap,fail){
  if(limit<1||limit>cap||c.eff>limit+2||c.d>limit)return empty(2);
  if(c.sign===0)return empty(0);
  if(fail)return {...empty(3),alloc:[c.length,0]};
  const digits=[];
  for(let k=0;k<c.length;k++)digits.push(c.text.charCodeAt(c.eff-1-k-(c.scale>0&&k>=c.scale?1:0))-48);
  return {status:0,length:c.length,scale:c.scale,sign:c.sign,digits,alloc:[c.length]};
}
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
let cases=0,mismatch=0,status={};
for(let c=0n;c<=600n;c++)for(let s=0;s<=8;s++)for(let sign of [-1,1])
for(let lim=-1;lim<=12;lim++)for(let cap of [4096,16384])for(let fail of [false,true]){
 const x=canon(c,s,sign), a=old(x.text,lim,cap,fail);cases++;
 if(!same(a,via(x,lim,cap,fail)))mismatch++;
 status[a.status]=(status[a.status]||0)+1;
}
const directs=[
 [1n,5,1,[[5,16384],[6,16384]]],
 [99999n,0,-1,[[5,16384],[6,16384]]],
 [12000n,0,1,[[5,16384],[6,16384]]],
 [12000n,3,-1,[[5,16384],[6,16384]]],
 [1n,16384,1,[[16384,16384],[16384,4096]]],
 [BigInt("9".repeat(16384)),0,-1,[[16384,16384],[16384,4096]]],
 [BigInt("9".repeat(4097)),0,1,[[4097,4096],[4097,16384]]]
];
let directed=0;
for(let [c,s,sign,pairs] of directs)for(let [lim,cap] of pairs)for(let fail of [false,true]){
 const x=canon(c,s,sign);directed++;
 if(!same(old(x.text,lim,cap,fail),via(x,lim,cap,fail)))mismatch++;
}
```

Across repeated operations, old each fact read visits D+(dot?1:0) grammar characters excluding sign, then copies L digits by backward walk. New one canonical producer verification (D digit checks plus optional dot/sign/.0 checks) then each eligible read exactly L direct stores. No per-read Decimal allocation removal; extra scalar checks, enlarged binding storage and existing ArrayList growth costs can outweigh short or one-use facts. Example real source shape: let base=-12345.6789; let up=base+0.0001; let down=base-0.0001; let double=base+base; _zag_println(base); base=base+12345.6789; six original base references if actual straight-line pass reaches them; D9 dot1 L9 gives old60 grammar character visits, one proof D9+sign/dot, same fresh9 digits per read. Exact mathematical up−12345.6788, down−12345.679, double−24691.3578, replacement zero. Existing native println and integer-category .0 behavior must be measured, not assumed. If ad27_program already rewrites group, no claim for these sites. Wider reused facts give proportionally larger source grammar work reduction, not measured speed. Whole matched C17/C++20 exact controls and protected gates required; no comparison of exact vs estimated as same semantics.

## Exact inert source specimen

Prospective research file zag-poc/research/decimal_binding_text_shape/specimen.syl {"bytes":8739,"sha256":"51470a78b61c6d8d27f4a09646e3da67d394fb702866f31e6c91ce090684ef3c","gitBlob":"9473af4190a9f9806d3ba0d42dc9a5f5e33761b2"}. Calls actual Decimal parser and exact_decimal_text formatter/release; internally verifies canonical text once at seal, shape scalar-only, direct exact fresh allocation/copy only under stipulated owner, otherwise original parser. Two fresh independent candidate allocations compare against actual old parser, successful nonzero returned pointers must not alias each other or original. Same-length foreign-owner invalid 1x.3 and changed width 02.3 exercise fallback and explicit used flag false. 13 cases including exact statuses, zeros/sign/trailing zeros, synthesized integer suffix, displayed leading-zero limit, invalid limit, public vs expanded4097. None compiled/run. Owner flag is standalone premise, not runtime authority/provenance. Actual allocator-fault ordinal must still be tested in legitimate strict environment.

```sylor
// Inert canonical text shape model, not active compiler integration.
// Uses the actual existing Decimal parser, formatter and release functions.
@import("../../selfhost/exact_decimal.syl")
@import("std:rt")

struct DbShape {
    valid: bool, length: i32, scale: i32, sign: i32,
    numeric_digits: i32, effective_len: i32, stored_len: i32,
}
fn db_none() DbShape { return DbShape{}; }

fn db_max(a: i32, b: i32) i32 {
    if (a>b) { return a; }
    return b;
}
// Model producer verifies the actual generated text once against owned value.
// The future real compiler must establish immutable exact fact ownership.
fn db_seal(value: @borrows *Decimal, text: @borrows []u8) DbShape {
    if (value.*.status != decimal_ok()) { return db_none(); }
    let length: i32 = value.*.length;
    let scale: i32 = value.*.scale;
    let sign: i32 = value.*.sign;
    if (sign == 0) {
        if (length != 0 || scale != 0 || !@strEq(text,"0.0")) { return db_none(); }
        return DbShape{.valid=true,.length=0,.scale=0,.sign=0,
            .numeric_digits=1,.effective_len=1,.stored_len=3};
    }
    if ((sign != 1 && sign != 0-1) || length <= 0 || length > 16384 ||
        scale < 0 || scale > 16384) { return db_none(); }
    if (decimal_digit(value,length-1) == 0 ||
        (scale > 0 && decimal_digit(value,0) == 0)) { return db_none(); }
    let d: i32 = db_max(length,scale+1);
    let effective: i32 = d;
    if (scale > 0) { effective = effective+1; }
    if (sign < 0) { effective = effective+1; }
    let stored: i32 = effective;
    if (scale == 0) { stored = stored+2; }
    if (text.len != stored) { return db_none(); }
    let pos: i32 = 0;
    if (sign < 0) {
        if (text[0] != '-') { return db_none(); }
        pos = 1;
    }
    let k: i32 = db_max(length-1,scale);
    while (k >= 0) {
        if (k == scale-1) {
            if (pos >= effective || text[pos] != '.') { return db_none(); }
            pos = pos+1;
        }
        let digit: i32 = decimal_digit(value,k);
        if (digit < 0 || digit > 9 || pos >= effective ||
            (text[pos] as i32) != 48+digit) { return db_none(); }
        pos = pos+1;
        k = k-1;
    }
    if (pos != effective) { return db_none(); }
    if (scale == 0 && (text[effective] != '.' || text[effective+1] != '0')) {
        return db_none();
    }
    return DbShape{.valid=true,.length=length,.scale=scale,.sign=sign,
        .numeric_digits=d,.effective_len=effective,.stored_len=stored};
}
fn db_old(text: @borrows []u8, limit: i32, expanded: bool) Decimal {
    let effective: []u8 = text;
    if (text.len >= 3 && text[text.len-2] == '.' && text[text.len-1] == '0') {
        effective = text[0..text.len-2];
    }
    return decimal_parse_capacity(effective,limit,expanded);
}
fn db_structural(shape: DbShape, size: i32) bool {
    if (!shape.valid || size != shape.stored_len) { return false; }
    if (shape.sign == 0) {
        return shape.length == 0 && shape.scale == 0 && shape.numeric_digits == 1 &&
            shape.effective_len == 1 && shape.stored_len == 3;
    }
    if ((shape.sign != 1 && shape.sign != 0-1) || shape.length <= 0 ||
        shape.length > 16384 || shape.scale < 0 || shape.scale > 16384) { return false; }
    let d: i32 = db_max(shape.length,shape.scale+1);
    let e: i32 = d;
    if (shape.scale > 0) { e = e+1; }
    if (shape.sign < 0) { e = e+1; }
    let f: i32 = e;
    if (shape.scale == 0) { f = f+2; }
    return d == shape.numeric_digits && e == shape.effective_len && f == shape.stored_len;
}
// same_owner is ONLY a stipulated premise of the standalone model.
// It is not a proof token or runtime-supplied authority in the compiler.
fn db_read(text: @borrows []u8, shape: DbShape, same_owner: bool,
           limit: i32, expanded: bool, used: @borrows_mut *bool) Decimal {
    used.* = false;
    if (!same_owner || !db_structural(shape,text.len)) { return db_old(text,limit,expanded); }
    used.* = true;
    if (limit < 1 || limit > decimal_capacity(expanded) ||
        shape.effective_len > limit+2 || shape.numeric_digits > limit) {
        return decimal_empty(decimal_limit());
    }
    if (shape.sign == 0) { return decimal_empty(decimal_ok()); }
    unsafe {
        // Preserve the exact old fresh allocation and failure/status order.
        let digits: *u8 = _zag_malloc(shape.length) as *u8;
        if (digits == null as *u8) { return decimal_empty(decimal_allocation_failed()); }
        let k: i32 = 0;
        while (k < shape.length) {
            let i: i32 = shape.effective_len-1-k;
            if (shape.scale > 0 && k >= shape.scale) { i = i-1; }
            digits[k] = ((text[i] as i32)-48) as u8;
            k = k+1;
        }
        return Decimal{.digits=digits,.length=shape.length,.scale=shape.scale,
            .sign=shape.sign,.status=decimal_ok()};
    }
}
fn db_equal(a: @borrows *Decimal, b: @borrows *Decimal) bool {
    if (a.*.status != b.*.status || a.*.length != b.*.length ||
        a.*.scale != b.*.scale || a.*.sign != b.*.sign) { return false; }
    let i: i32 = 0;
    while (i < a.*.length) {
        if (decimal_digit(a,i) != decimal_digit(b,i)) { return false; }
        i = i+1;
    }
    return true;
}
fn db_case(source: @borrows []u8, create_limit: i32, read_limit: i32,
           expanded: bool, status: i32, length: i32, scale: i32, sign: i32) bool {
    let v: Decimal = decimal_parse_capacity(source,create_limit,true);
    if (v.status != decimal_ok()) { decimal_free(&v); return false; }
    let text: []u8 = exact_decimal_text(&v);
    if (text.len == 0) { decimal_free(&v); return false; }
    let shape: DbShape = db_seal(&v,text);
    let first_used: bool = false;
    let later_used: bool = false;
    let a: Decimal = db_old(text,read_limit,expanded);
    let b: Decimal = db_read(text,shape,true,read_limit,expanded,&first_used);
    let c: Decimal = db_read(text,shape,true,read_limit,expanded,&later_used);
    let ok: bool = first_used && later_used && db_equal(&a,&b) && db_equal(&a,&c) &&
        b.status == status && b.length == length && b.scale == scale && b.sign == sign;
    if (status == decimal_ok() && length > 0) {
        if (a.digits == b.digits || a.digits == c.digits || b.digits == c.digits ||
            b.digits == v.digits || c.digits == v.digits) { ok = false; }
    }
    decimal_free(&a); decimal_free(&b); decimal_free(&c);
    _zag_free(_zag_slice_ptr(text));
    decimal_free(&v);
    return ok;
}
fn db_foreign_owner() bool {
    let v: Decimal = decimal_parse_capacity("12.3",4,true);
    if (v.status != decimal_ok()) { decimal_free(&v); return false; }
    let text: []u8 = exact_decimal_text(&v);
    if (text.len == 0) { decimal_free(&v); return false; }
    let shape: DbShape = db_seal(&v,text);
    if (!shape.valid) {
        _zag_free(_zag_slice_ptr(text)); decimal_free(&v);
        return false;
    }
    let used: bool = true;
    // Same length, entirely different owner and invalid character.
    let a: Decimal = db_read("1x.3",shape,false,8,true,&used);
    let ok: bool = !used && a.status == decimal_invalid();
    decimal_free(&a);
    // Same length but newly introduced leading zero changes coefficient width.
    let b: Decimal = db_read("02.3",shape,false,8,true,&used);
    if (used || b.status != decimal_ok() || b.length != 2 ||
        b.scale != 1 || b.sign != 1 || decimal_digit(&b,0)!=3 ||
        decimal_digit(&b,1)!=2) { ok = false; }
    decimal_free(&b);
    _zag_free(_zag_slice_ptr(text)); decimal_free(&v);
    return ok;
}
fn db_large() bool {
    let length: i32 = 4097;
    let buf: *u8 = _zag_malloc(length) as *u8;
    if (buf == null as *u8) { return false; }
    unsafe {
        let i: i32 = 0;
        while (i < length) { buf[i] = '9'; i = i+1; }
    }
    let ok: bool = db_case(buf[0..length],4097,4097,true,0,4097,0,1) &&
        db_case(buf[0..length],4097,4097,false,2,0,0,0);
    _zag_free(buf as *i8);
    return ok;
}
pub fn main() i32 {
    if (!db_case("0",1,1,true,0,0,0,0)) { return 1; }
    if (!db_case("-000.00",5,1,true,0,0,0,0)) { return 2; }
    if (!db_case(".00001",5,5,true,2,0,0,0)) { return 3; }
    if (!db_case(".00001",5,6,true,0,1,5,1)) { return 4; }
    if (!db_case("-99999",5,5,true,0,5,0,0-1)) { return 5; }
    if (!db_case("12000",5,5,true,0,5,0,1)) { return 6; }
    if (!db_case("-123.4500",7,5,true,0,5,2,0-1)) { return 7; }
    if (!db_case("00012.3400",9,4,true,0,4,2,1)) { return 8; }
    if (!db_case("123.00",5,3,true,0,3,0,1)) { return 9; }
    if (!db_case("1.25",3,0,true,2,0,0,0)) { return 10; }
    if (!db_case("1.25",3,16385,true,2,0,0,0)) { return 11; }
    if (!db_foreign_owner()) { return 12; }
    if (!db_large()) { return 13; }
    _zag_println("decimal binding text shape witness ok");
    return 0;
}
```

Future legitimate validation: exact actual source owner/lifetime/affine and constructor closure, full original strict/default/checked compiler and exact proposal after known mixed research purity governance blocker legitimately resolved, no --no-analyze/project exclusion/SDK workaround. Actual matched status/format/diagnostic/source/byte and real resource/fault ordinal comparisons; reset/shadow/rebind/unknown slot/pointer alias/call/short-circuit, exact expanded/public caps, typed/legacy/dynamic/whole-format distinctions, full original decimal tests and strict self-host/fixpoint protected. Record actual owner-bound accepted fact witness and real repeated reads only. Performance-first then efficiency-afterward and fair C17/C++20 exact controls. No fraction policy change, measured speed, native/recursive improvement or activation claim.
