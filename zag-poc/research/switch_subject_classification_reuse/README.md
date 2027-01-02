# Archimedes source-only reuse of the already classified switch subject in x86 frame scan V2

Independent source-review correction: explicit static normalization alias refusal, plus three exact stipulated same-name alias fallback negatives. Previous note {"bytes":20478,"sha256":"08b62b44c20395e8d5c3b4a1c351d2e1870c56094c0d9a19677480d33110fefe","gitBlob":"a275813206cc2d81030c5a7c29c17ac0cceae1f5"} and specimen {"bytes":7531,"sha256":"be11c03d65e17d1adc02d00261135fa7838e1bbfba695b87d217919bede65010","gitBlob":"8cd4ec709b8a16789a72502f6f199b656220715e"} retained unchanged in V1 history. No actual compiler source changed.

**Inert research, active/compiler/native HOLD.** Pinned actual Sylorlabs/Sylor codex/sylor-2027 `7dc5cb5c49cd0fe35122399292858a344ab9f9fb`, tree `43783c52fffb183826ae1bd351df45f5d55452d6`, sole direct parent `5aec35347f7856f9667e9aaaed4130286520a177`, complete untruncated recursive 4,133 entries. No repository/active source write, native compiler/test/build/benchmark/strict bypass, no activation. This is a genuine duplicate semantic query within a currently active x86 own-compiler path, not the earlier separate async-body classifier traversal, lexical binding lookup, layout-prefix, exact exponent/decimal/alignment, Wasm ordinal, suffix, empty-record row or exact range sum. Actual origin already has the lexical binding idea (`ephemeral-lexical-binding-witness-source.md` blob4fca153994dfc7180925aec0a485535db9018f3a), so that was deliberately not repeated. Prior async scan note covers the extra `cg_body_has_async_spawn` statement-only traversal, not the immediate switch subject double classification.

## Actual source and exact repeated operation

- `zag-poc/selfhost/native/ncodegen_scan.syl` blob34e07149e01233da42a9e45a5a9549fb19d94df4, 55,283B SHA e3f82b5af86420bcda367f02162a6efe3981848a1c5884405a04934a30186213. L582–610 expression switch: L587–588 initializes sw_uname2 and evaluates `cg_switch_kind(cg, sw, cg_scan_typeof(sc,cg,sw.subject), &sw_uname2)`; L589 immediately calls `cg_scan_switch_subject_words(sc,cg,sw)` before recursive subject and arm scan. L760–793 statement switch: L771–772 identical first observation; L773 calls same subject-size helper, then subject/arm scan. L436–445 helper explicitly recomputes `cg_scan_typeof` and `cg_switch_kind` into fresh un, then for kind2 calls `cg_agg_words(cg,un)` once and floors2, otherwise returns2. Bounded whole-file exact textual calls are these two and one definition. The first classified kind/name is already retained for union capture payload typing L596–604 / L780–788. No statement/body/capture registration between first classification and duplicate one. Existing expression result words L481–485 and L589 remain a separate operation. No frame tightening: **pre-scan enum/scalar default is intentionally2**, while the lowering helper `cg_switch_subject_words` in ncodegen.syl L7036–7043 returns1 for nonunion. Do not substitute that lowering helper or alter floor, union aggregate width, result/capture/frame word formulas.
- `zag-poc/selfhost/native/ncodegen.syl` bloba176bb7e925302a13c2841138d3615a11028f22e,726,732B SHA4dc63e14… actual L7001–7023 classifier precedence: normalize type, peel one leading pointer, typed union first then typed enum, otherwise empty arms/tags→plain value0, else first-tag union discovery in source order before enum discovery, else0. L7036–7052 ordinary lowering helper and materialization separate. Actual same module imports ncodegen_scan L47; `cg_lower_fn` L8110–8156 builds stable parameter map and frame pre-scan, invokes `cg_scan_body` L8150, then align and free scan map. Actual native driver znc.syl blob790dce7459d2764ae3909925b01fca01c733396b imports x86 native codegen. This is used in ordinary source, not external workload.
- Actual `cg_scan_typeof` L85–103 direct id path closure name, first exact name map match (including empty raw type), separately global/fn/const fallback. L127–133 field whose exact fname is '*' recursively observes base then strips one leading pointer or returns empty. For one dereference of a direct id, neither branch performs allocating generic expression/method concatenation. `cg_is_clos_name`/prefix byte comparison actual ncodegen_generics.syl blob058e79fa1f5af9dc308b75567b98328ab8f2598a L115–133; global type lookup ncodegen.syl L529–533. ncodegen_env.syl blob6ffbd76f88581f568aabfa3ff85edf8dcc7a2f5f L49–52 cg_decl_index only returns existing index/null, L58–67 and87–102 function index/symbol read, L158 onward desugared constant declaration read. `cg_norm_type` in ncodegen_types.syl blob0eed3c8063e4903c96f40d1a6e043942a7982aa9 L301–328 can allocate for generic application or pointer rewriting. Existing exact `is_generic_app` parse.syl L2001–2004 requires trailing ']' and '[' after first position; a plain nonempty first-not-'*'/last-not-']' spelling excludes both allocating normalization branches. Static aliases rns_3/quire/bool map fixed literals. A same-name output guard is not sufficient alone: if a normalized declaration is unavailable, an original first-tag fallback could independently find a declaration named precisely the raw alias. V2 explicitly refuses all three raw spellings before reuse, irrespective of classifier result.
- Actual ncodegen_layout.syl blob41d116d8b481f987e66a87bd8a480caf3c1644b9 L503–520 and568–579 typed union/enum lookups read existing source-ordered index and exact names; L547–563/594–610 fallback scans source order and returns borrowed names; L418–430 agg words uses original layout functions and remains once. decl_lookup.syl blob72ff68f4673b17074e88708a9386ee32dfce28d4 L100–108 reads existing heads/next or linear fallback; no lazy index build at these exact calls, no cache change needed. This is a local read-only witness; ordinary valid index/AST/scan-map ownership/lifetime still required. Keep any uncertain/malformed input, native allocator/error-order/opaque effect risk or mutation on old path.

## First narrow prospective admission and exact semantics

Only subject AST shape direct `.id` or `.fld` with exact fname '*' and base direct `.id`; preserve original first type observation and classifier, bind first raw type to a local, do not reconstruct it. Require nonempty raw type not starting '*' and not ending ']', explicitly not any of the exact static normalization aliases rns_3, quire, bool, and classifier kind1 or2 with exact same name bytes as raw type. Genuine normal consistent declaration index and immediately unchanged owner/scoped map, AST and symbol metadata required. This intentionally holds generic/pointer/static-alias normalization and unknown/first-tag fallback, scalar/other AST forms. With the identity normalizer restricted by all those guards, the normalizer returns raw type bytes unchanged; under valid declaration lookup the same-name condition consequently cannot have arisen from a first-tag fallback of a differently normalized name. In the admitted typed union/enum lane, raw type is a borrowed/stable string, classifier reads immutable declaration/index state, result name equals first observed type, and the old immediately adjacent repeat would return same kind/name; no fresh authority or alias assumptions. If no proof, retain exact existing second call and all old behavior. No global cache, pointer retention, new result lifetime, function signature sharing across lowering, cross-node reuse or mutation epochs; not a runtime-supplied stability flag.

Prospective independent small helper `cg_scan_subject_words_from_kind(cg,kind,uname)` would be exactly the existing size portion L439–445 (kind2 -> `cg_agg_words` once/floor2; otherwise2). The old helper remains for held cases. At each exact pair, if admitted, only the second duplicate subject type and classifier are replaced by same-kind/name size helper at the original expression position. Preserve relative evaluation order with original running word load and result words, recursive subject/arm and type map mutations, capture payload typing, all prior error checks and entire frame result. Do not reuse through any recursive call, bind, retype, allocator/unknown effect or separate expression entry. No actual patch made. Existing type observation can query declaration or symbol read paths, but the proposed admission excludes all known allocating `cg_scan_typeof` branches (calls, ordinary fields, switch result typing, etc.); still verify source/native ownership and original exceptional behavior before activation. Any strict uncertainty HOLD.

Work accounting, source-derived only: each admitted actual switch has two original root type queries and two full classifiers; one already needed for captures. Reuse gives 2→1 each, not a new layout query reduction. For direct id this saves one type-node visit; for dereferenced direct id two (field+id). Exactly one aggregate words call stays present for union, zero for enum. Equality/decl index bucket operations inside removed classifier are eliminated as a consequence, not estimated as cycles. No dynamic execution frequency or speed. For the own compiler source, six exact typed direct dereference statement-switch spellings in ncodegen_scan itself: L86 `n.*` (parameter *Node), L372 `narg.*` (local explicit *Node L371), L393 `arg.*` (local explicit *Node L391), L452 `last.*` (local *Node L451), L489 `n.*` (parameter *Node), L650 `s.*` (local *Node L649). L108 ncodegen_generics.syl actual `return switch(n.*)` (parameter *Node L107) adds real expression form. AST source parse.syl blob1a58c7cf1c6c0b9221453503eb5b62582a14f884 L713–716 builds `mk_field(e,fname)`, L1272–1311 switch parser retains subject; ast.syl blob66c2c625cb3c01ad6b692c6dc2337df8cd5e0a0f L135 Field, L148 Node union, L217 mk_field. These seven literal source sites are ordinary examples, NOT measured parsed/lowered events. If each is actually visited once in its own source pre-scan with canonical observed Node union and ownership gate, predicts seven duplicate classifier invocations and 14 recursive type-node observations removed (14→7 root calls,28→14 node calls,14→7 classifier calls); no assumption that every listed site reaches candidate or same frequency. The single-function/candidate receipt must compare original parsed owned AST facts and refuse mismatches.

## Falsifiable inert specimen (standalone source; no active imports)

Exact prospective file `switch_subject_scan_witness.syl` {"bytes":8816,"sha256":"6b0642f704210f66e6d643dc33ab77c765f359b5c0e80736d1a4ffc495dce3f6","gitBlob":"6e27899561d48c948771f6afbc6eb201a579620d"}. It models stipulated before/after type observations, small fixed synthetic union/enum table, typed-before-first-tag precedence, original pre-scan word floor, actual local reuse boundary shape and unchanged result/capture contributions. The type normalizer, actual AST, real declaration table and whole frame traversal are *not* implemented in this inert model; `stable` is only a stipulated premise for a mutation negative control, never an authenticated input or future active flag. Unknown classification/width, generic normalization and out-of-window behavior remain baseline. Model assertions use the old two observations as a distinct comparison and fixed expected type/name/frame/layout/counts for both. Source fixtures uncompiled/unrun. All 14 fixed frame totals independently checked as prior+subject+result+capture (no actual target execution). Expected counts: first four admitted (roots/kinds2→1; direct/deref node counts2→1 or4→2), remaining ten old2 unchanged; all old/new layout counts equal (one union, zero enum/scalar). Explicit over-reserved nonunion retains2 despite actual lowering1. Case11 second observation changes from UFirst to USecond across stipulated mutation, old and shadow both recalculate; no stale reuse. New cases12–14 deliberately stipulate absent normalized names ZnrtRns/ZnrtQuire/i32 but original first-tag fallback unions named raw rns_3/quire/bool, so classifier name equals raw, shape and stability otherwise valid, and the new explicit alias guard alone holds. Each tests old and shadow exact classification/raw alias, unchanged two type/classifier queries, one layout query, floor2, and frames4/5/6 respectively. This is a source-derived countermodel to the previous guard, not a claim such declaration state is supported under actual strict program analysis. Shared tag controls prove typed USecond/ESecond before fallback UFirst. Tiny union floor2. Generic fixture stipulated normalized spelling only, no actual mangle claim.

```sylor
// Inert source model. No compiler imports or activation.
// Stipulated type observations and fixed synthetic union/enum metadata.
struct SsObs { raw: []u8, norm: []u8 }
struct SsClass { kind: i32, name: []u8 }
struct SsCounts { roots: i32, nodes: i32, kinds: i32, layouts: i32 }
struct SsInput {
    shape: i32, stable: bool, before: SsObs, after: SsObs,
    has_tag: bool, tag: []u8, prior: i32, result_words: i32, capture_words: i32,
}
struct SsOutcome {
    capture: SsClass, reserve: SsClass, subject_words: i32, frame_words: i32,
    admitted: bool, counts: SsCounts,
}

fn ss_obs(raw: []u8, norm: []u8) SsObs { return SsObs{.raw=raw,.norm=norm}; }
fn ss_class(kind: i32, name: []u8) SsClass { return SsClass{.kind=kind,.name=name}; }
fn ss_same(a: SsClass, b: SsClass) bool {
    return a.kind == b.kind && @strEq(a.name,b.name);
}
fn ss_observe(input: SsInput, second: bool, counts: *SsCounts) SsObs {
    counts.*.roots = counts.*.roots + 1;
    // Only the admitted source AST shapes imply exact node counts.
    if (input.shape == 1) { counts.*.nodes = counts.*.nodes + 1; }
    if (input.shape == 2) { counts.*.nodes = counts.*.nodes + 2; }
    if (second) { return input.after; }
    return input.before;
}
fn ss_kind(obs: SsObs, has_tag: bool, tag: []u8, counts: *SsCounts) SsClass {
    counts.*.kinds = counts.*.kinds + 1;
    // The normalizer result is supplied by the fixture, NOT reimplemented.
    let t: []u8 = obs.norm;
    if (t.len > 1 && t[0] == '*') { t = t[1..]; }
    if (@strEq(t,"UFirst") || @strEq(t,"USecond") || @strEq(t,"Tiny")) {
        return ss_class(2,t);
    }
    if (@strEq(t,"EFirst") || @strEq(t,"ESecond")) { return ss_class(1,t); }
    if (!has_tag) { return ss_class(0,""); }
    // Deliberately ambiguous first tag: union/source order wins fallback.
    if (@strEq(tag,"shared")) { return ss_class(2,"UFirst"); }
    if (@strEq(tag,"second-only")) { return ss_class(2,"USecond"); }
    if (@strEq(tag,"enum-only")) { return ss_class(1,"EFirst"); }
    // Adversarial stipulated declaration set: normalized alias names absent,
    // but an old first-tag fallback finds a union named the raw alias.
    if (@strEq(tag,"raw-rns")) { return ss_class(2,"rns_3"); }
    if (@strEq(tag,"raw-quire")) { return ss_class(2,"quire"); }
    if (@strEq(tag,"raw-bool")) { return ss_class(2,"bool"); }
    return ss_class(0,"");
}
fn ss_words(classified: SsClass, counts: *SsCounts) i32 {
    if (classified.kind == 2) {
        counts.*.layouts = counts.*.layouts + 1;
        let w: i32 = 1;
        if (@strEq(classified.name,"UFirst")) { w = 4; }
        if (@strEq(classified.name,"USecond")) { w = 5; }
        if (w < 2) { return 2; }
        return w;
    }
    // IMPORTANT: pre-scan default is 2, unlike lowering subject helper (1).
    return 2;
}
fn ss_finish(input: SsInput, capture: SsClass, reserve: SsClass,
             admitted: bool, counts: *SsCounts) SsOutcome {
    let words: i32 = ss_words(reserve,counts);
    return SsOutcome{.capture=capture,.reserve=reserve,.subject_words=words,
        .frame_words=input.prior+words+input.result_words+input.capture_words,
        .admitted=admitted,.counts=counts.*};
}
fn ss_old(input: SsInput) SsOutcome {
    let counts: SsCounts = SsCounts{};
    let first: SsObs = ss_observe(input,false,&counts);
    let capture: SsClass = ss_kind(first,input.has_tag,input.tag,&counts);
    let second: SsObs = ss_observe(input,true,&counts);
    let reserve: SsClass = ss_kind(second,input.has_tag,input.tag,&counts);
    return ss_finish(input,capture,reserve,false,&counts);
}
fn ss_admit(input: SsInput, observed: SsObs, capture: SsClass) bool {
    // stable is a deliberately stipulated model premise. Active source must
    // establish the immediate no-mutation window, not accept an input flag.
    if (!input.stable || (input.shape != 1 && input.shape != 2)) { return false; }
    let t: []u8 = observed.raw;
    if (t.len == 0 || t[0] == '*' || t[t.len-1] == ']') { return false; }
    // Actual cg_norm_type has these three static rewrites. Same raw classifier
    // name alone cannot distinguish a typed hit from an alias-named fallback.
    if (@strEq(t,"rns_3") || @strEq(t,"quire") || @strEq(t,"bool")) { return false; }
    if (capture.kind != 1 && capture.kind != 2) { return false; }
    return @strEq(capture.name,t);
}
fn ss_shadow(input: SsInput) SsOutcome {
    let counts: SsCounts = SsCounts{};
    let first: SsObs = ss_observe(input,false,&counts);
    let capture: SsClass = ss_kind(first,input.has_tag,input.tag,&counts);
    if (ss_admit(input,first,capture)) {
        return ss_finish(input,capture,capture,true,&counts);
    }
    let second: SsObs = ss_observe(input,true,&counts);
    let reserve: SsClass = ss_kind(second,input.has_tag,input.tag,&counts);
    return ss_finish(input,capture,reserve,false,&counts);
}
fn ss_case(shape: i32, stable: bool, before: SsObs, after: SsObs, tag: []u8,
           prior: i32, result: i32, captures: i32) SsInput {
    return SsInput{.shape=shape,.stable=stable,.before=before,.after=after,
        .has_tag=tag.len>0,.tag=tag,.prior=prior,.result_words=result,.capture_words=captures};
}
fn ss_check(input: SsInput, admit: bool, capture: SsClass, reserve: SsClass,
             words: i32, frame: i32, layout_calls: i32) bool {
    let old: SsOutcome = ss_old(input);
    let next: SsOutcome = ss_shadow(input);
    if (!ss_same(old.capture,capture) || !ss_same(old.reserve,reserve) ||
        !ss_same(next.capture,capture) || !ss_same(next.reserve,reserve)) { return false; }
    if (old.subject_words != words || next.subject_words != words ||
        old.frame_words != frame || next.frame_words != frame ||
        old.admitted || next.admitted != admit) { return false; }
    let expected: i32 = 2;
    if (admit) { expected = 1; }
    if (old.counts.roots != 2 || old.counts.kinds != 2 ||
        next.counts.roots != expected || next.counts.kinds != expected ||
        old.counts.layouts != layout_calls || next.counts.layouts != layout_calls) { return false; }
    if (input.shape == 1 || input.shape == 2) {
        if (old.counts.nodes != 2*input.shape || next.counts.nodes != expected*input.shape) {
            return false;
        }
    }
    return true;
}
pub fn main() i32 {
    let u1: SsObs = ss_obs("UFirst","UFirst");
    let u2: SsObs = ss_obs("USecond","USecond");
    let tiny: SsObs = ss_obs("Tiny","Tiny");
    let enum2: SsObs = ss_obs("ESecond","ESecond");
    let scalar: SsObs = ss_obs("i64","i64");
    let missing: SsObs = ss_obs("","");
    let ptr: SsObs = ss_obs("*USecond","*USecond");
    // Stipulated generic normalization, not a claim of actual mangled spelling.
    let generic: SsObs = ss_obs("Example[u8]","USecond");
    let c1: SsClass = ss_class(2,"UFirst");
    let c2: SsClass = ss_class(2,"USecond");
    let ct: SsClass = ss_class(2,"Tiny");
    let ce: SsClass = ss_class(1,"ESecond");
    let cv: SsClass = ss_class(0,"");
    if (!ss_check(ss_case(1,true,u2,u2,"shared",10,2,1),true,c2,c2,5,18,1)) { return 1; }
    if (!ss_check(ss_case(2,true,u1,u1,"shared",7,0,2),true,c1,c1,4,13,1)) { return 2; }
    if (!ss_check(ss_case(2,true,tiny,tiny,"shared",1,0,0),true,ct,ct,2,3,1)) { return 3; }
    if (!ss_check(ss_case(1,true,enum2,enum2,"shared",3,2,1),true,ce,ce,2,8,0)) { return 4; }
    if (!ss_check(ss_case(1,true,scalar,scalar,"14",4,0,0),false,cv,cv,2,6,0)) { return 5; }
    if (!ss_check(ss_case(1,true,missing,missing,"shared",5,0,1),false,c1,c1,4,10,1)) { return 6; }
    if (!ss_check(ss_case(1,true,missing,missing,"",5,0,0),false,cv,cv,2,7,0)) { return 7; }
    if (!ss_check(ss_case(1,true,ptr,ptr,"shared",2,0,0),false,c2,c2,5,7,1)) { return 8; }
    if (!ss_check(ss_case(1,true,generic,generic,"shared",2,0,0),false,c2,c2,5,7,1)) { return 9; }
    if (!ss_check(ss_case(3,true,u2,u2,"shared",2,0,0),false,c2,c2,5,7,1)) { return 10; }
    // Countermodel for illicit reuse across a rebind: first and second differ.
    if (!ss_check(ss_case(2,false,u1,u2,"shared",1,0,0),false,c1,c2,5,6,1)) { return 11; }
    // All three normalized names are absent in this stipulated table.
    // Old fallback finds exact RAW alias name; admissibility still refuses.
    let ar: SsObs = ss_obs("rns_3","ZnrtRns");
    let aq: SsObs = ss_obs("quire","ZnrtQuire");
    let ab: SsObs = ss_obs("bool","i32");
    let car: SsClass = ss_class(2,"rns_3");
    let caq: SsClass = ss_class(2,"quire");
    let cab: SsClass = ss_class(2,"bool");
    if (!ss_check(ss_case(1,true,ar,ar,"raw-rns",2,0,0),false,car,car,2,4,1)) { return 12; }
    if (!ss_check(ss_case(1,true,aq,aq,"raw-quire",3,0,0),false,caq,caq,2,5,1)) { return 13; }
    if (!ss_check(ss_case(1,true,ab,ab,"raw-bool",4,0,0),false,cab,cab,2,6,1)) { return 14; }
    _zag_println("switch scan subject witness ok");
    return 0;
}
```

## Ordinary future falsification and protected work

Independent source review exact current AST shape, read-only closure, nonallocating type normalization and owner adjacency first. Then only ordinary sanctioned strict full source environment after separate known foreign-research/purity/strict governance blocker is resolved; no --no-analyze, reduced checkout, SDK or native workaround. Compile/run exact standalone source normally in supported x86 strict/default/checked paths, expect `switch scan subject witness ok\n`, exit0 stderr0, every nonzero/red preserved. This only proves model shape if successful. Actual own-source observation must then instrument *both* currently executed type queries and classifier results without activation, compare exact old/current kind+name/order, old/new hypothetical subject words, actual pre-scan total and alignment, existing lowered frame words, capture type payloads, all labels/emitted object or executable bytes and diagnostics. Cover actual ordinary statement+expression switches, typed unions/enum sharing tag names and first enum/union fallback, no arms/empty tags, small union floor and large aggregate, direct typed id and deref id, unknown calls or aggregate fields, alias/re-let and differing capture type, generic/pointer/static-alias held cases (including synthetic same-name alias fallback), malformed/overflow/unknown strict refusals. Use full original compiler tests and strict self-host/fixpoint gates before proposed integration review; x86 lane only, ARM/i686/other backends unchanged. Fair optimized C/C++ controls for equivalent actual workload and emitted output only after ordinary verified environment (their optimizers may already inline/remove identical queries); no timing inference from static counts. Performance-first then efficiency protected non-regression remains mandatory. No measured speed, real strict result, self-host/fixpoint or recursive improvement claim.

Disposition: real narrow duplicate semantic work found; inert source candidate only, actual admission/ownership/strict/native integration and timing HOLD.
