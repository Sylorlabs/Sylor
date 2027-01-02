# Archimedes self-application: a local certificate for absent struct field-store effect obligations (source-only)

Pinned actual public Sylorlabs/Sylor codex/sylor-2027 ad3360b7fee4e4517022e491c5c6a84e2023a8fb, tree 0e672275e3b3711870c42597a8af34e5e09aa654, full untruncated 4,125 node inventory. The current scheduled pass stays source-only: no ordinary/strict compiler execution, actual build, benchmark, profiling, active source/compiler change, denied VM or alternate gate/cleanliness workaround. All existing strict authority and latest actual native build HOLD remain. Independent source review accepted this inert research checkpoint. This is a proposed work-removal specimen, not activation, measured speed, or recursively improving compiler claim. Distinct from prior Wasm ordinal, suffix, layout-prefix, ephemeral lexical binding, effect graph scheduling and exact arithmetic work.

## Actual ordinary semantic work
- selfhost/sema.syl blob e69151ec4ec62c1bd1bc5e8c2418979522dd5e26: report_violations L2084–2097 makes a fresh declaration lookup, iterates every original declaration in order, invokes report_decl, store_decl, check_eu_decl; after loop frees only the lookup. store_decl L2105–2109 invokes store_fn L1658–1666 on each non-extern body, store_stmt L1676–1688 routes every let through store_let L1700–1715, first store_expr(l.expr). store_expr L1793–1802 reaches store_slit on .slit_. Actual store_slit L1837–1851 walks every source initializer, recursively checks its value, then calls struct_field_eff for outer field. That function L1625–1644 resolves the same struct name again via find_struct (L923–932), then sfeff switches exact selected declaration and sfeff_scan compares names in source order (first match returns p.eff, missing returns empty). row_forbidden L873–879 returns zero for empty. Only nonzero mask invokes exact contract_check L1645–1656 and val_eff; nested store_expr is mandatory even if no own field row.
- AST declaration fields are struct Param{name,pty,eff,contract,calign}, StructDecl.fields ArrayList[Param] and StructLit.fields ArrayList[FieldInit] (ast.syl blob66c2c625cb3c01ad6b692c6dc2337df8cd5e0a0f L22–23,65,136). Parser parse_field_list L1575–1601 resets p.fn_eff="" for each field, copies its actual resulting value into Param.eff. parse_type L447–514 ordinary scalar/pointer/array/generic types don't set fn_eff except nested parse_fn_type; parse_fn_type L388–414 records any actual function effect annotation. A candidate must read every actual stored eff field, not infer empty by mere type/name/annotation spelling.
- decl_lookup.syl blob72ff68f4673b17074e88708a9386ee32dfce28d4 L1–5 explicitly immutable declaration list/ordered full-name matching; DeclLookup.nodes borrowed, other arrays owned L15–26; decl_lookup_first/next L100–108 are read-only, full name equality remains in real find_struct. No caching across graph edits. report_violations owns table for duration. In the recursively traversed store_expr closure, store_call/store_call_params/val_eff/struct_field_eff/sfeff only read declarations, effect map and environment; contract_check calls diag_emit which constructs its own Diag and prints (diag.syl blob74749ad27a1539b27eb863f6c089c1da45293b70 L115–125). No caller-provided callback or declaration mutation is present. Outer typed local/assignment environment updates remain outside that expression walk. Retain exact source/diagnostic order, do not hold a borrowed field pointer beyond current selection, free nothing, use a local integer selected ordinal and bool only. Re-check real immutable scope before actual activation.
- Ordinary native znc.syl blob790dce7459d2764ae3909925b01c733396b imports ncodegen L18, sema L20, acodegen L53. Common front-end L1649–1680 first operators/arity/duplicate names/typed authority, then analyze + report_violations in front.effects, then run_analyzer with original strict authority. Direct x86 build L7637–7669 same actual primary typed/effect/analysis gates. The proposed work is that genuine ordinary semantic phase, not a shadow pass or earlier layout arithmetic. No new authority and no gate skipped.

## Exact compiler's own source witnesses
Original ncodegen.syl blob a176bb7e925302a13c2841138d3615a11028f22e Cg declaration L436–486 has 45 unique fields, 2,704-byte LF excerpt SHA621d9be24ca7b7e27dff08ccf7c411428cfe3790dbf638caec5aa49d43d76d58. Actual Cg literal L11492–11538, 1,373-byte LF excerpt SHA75d8b1a7d84b5ed4f46a0ff46ce35f5e330ac9c88f2469af20af7eda68af67a0, has 45 unique supplied fields exactly equal declaration membership, in partly different order. All declared types are ordinary non-function types; no function effect annotation stored by parser. Earlier 990→44 layout prefix proof is not this stage. Here baseline semantic first-match name comparisons are sum 1..45 = 1,035.
Original acodegen.syl blob db54a49e5e47ffb817eb849e9faf27d185fb0a3f ACg declaration L245–331 has 85 unique fields, 3,188-byte LF excerpt SHAcaecfac4ec07e9423b7b58f2ac79083402bbbd9b3126918be6b388f458a8a221. Actual ACg literal L10950–11034, 2,352-byte LF excerpt SHA6ba2e92b80016194eb4796f50ab52754d8fa39c7b26eb76468108a24633e4012, 85 unique supplied fields exactly equal declaration membership. All ordinary non-function types. Baseline semantic first-match name comparisons sum1..85=3,655. Both struct bodies are imported by ordinary compiler source. Source extraction verified actual full names, counts and membership; these are conditional static source-visit counts when ordinary semantic walk reaches these exact literal ASTs, not measured compiler call frequency, not a successful current strict self-host.

| Literal | Original same-declaration resolution calls | Proposed | Original field name comparisons | Proposed row length checks / name comparisons |
|---|---:|---:|---:|---:|
| Cg | 45 | 1 | 1,035 | 45 / 0 |
| ACg | 85 | 1 | 3,655 | 85 / 0 |
| Combined | 130 | 2 | 4,690 | 130 / 0 |
Original additionally invokes row_forbidden(empty) per field, proposed none on cert branch. Each selected declaration is still found using exact existing full name/hash chain. Nested store_expr and all ordinary authority unchanged. Field-name comparisons, row-length tests and hash/probe counts are different units: no derived instruction/FPS/runtime/percentage speed claims. A failed cert adds up to one bounded row-inspection pass (stops at first nonempty) and still removes repeat resolution; net performance on annotated and small cases is not established.

Actual declaration/initializer counts are pinned by their independent source digests. No full program census or extrapolated per-second work. Cg/ACg selected names are source-preserved through ordinary unaliased imports; strict compiler typed/duplicate checks remain mandatory before semantic proof. No bypass if actual current build cannot reach those witnesses.

## Proof: empty field row, not purity or authorization
Fix one immutable selected declaration D and source initializer name q. Original S(D,q) is first matching row string or empty. If D is a struct and every actual Param.eff.len is zero, then for any q (even missing, duplicate declaration names or repeated/reordered initializer names), S(D,q) = "". Thus row_forbidden(S(D,q)) = 0 and the original outer contract_check/val_eff would not run. Reusing only the selected declaration identity is exactly equivalent to repeating the same stable first-match find_struct; absence remains empty as old helper. For nonstruct selected edges and nonempty rows, do not certify; call original sfeff on same selected declaration using exact first-match semantics. Do not use struct_field_row_at (different fn-typed-only filtering) or substitute row_forbidden(nonempty)==0 for strict empty check. Unknown nonempty annotations and !e are retained even when current forbidden bits would be zero. Nothing asserts an empty fn row is pure: row_default_call("") is full universe 1023; later field calls and all unrelated effect, type, ownership, arity, duplicate, analyzer, source-closure and lowering authority are unchanged.

Case k=0: no new resolution or certificate; zero original work. Case k=1: same original resolution/field check, no row prepass; additional selection branch overhead remains possible. For k>=2, only attempt all-empty scan if actual declaration field count n <= k (avoids needless wide scan for sparse initializer); all-empty proof cost <= k field-length checks, original field queries have at least k first-name visits for nonempty full declarations. Nonempty certificate fallback may cost extra checks; must be measured and rejected if protected performance worsens. Change scope solely store_slit; preserve existing struct_field_eff and sfeff function definitions/call semantics for all other consumers. No map table, allocation, default flag, new persistent metadata, transfer, control/permission or lower-level code change.

Evaluate first nested store_expr before computing selected ordinal or checking rows, then every following nested store_expr in exactly original source/effect/diagnostic order, no skipping of children or nested struct checks. Pure earlier metadata reads within one already immutable declaration list are not user effects; preserve all external diagnostic operations. If owner/declaration/mutation authority cannot be proven, do not activate. Exact original expression and goal gates remain unchanged.

## Exact inert sole function substitution
Path zag-poc/selfhost/sema.syl, pre 94717B SHA e390bf224940f8a70e6841b67dd64bb451b5df4bc9645e05b9f583c8c6447f07, projected post 95875B SHA 0bd3953d55fe76e4dc8da16c6d7f3c4e4dd5e8e9e5e594a78594c8318c0899df. Unique no-terminal-LF preimage 773B SHA ace8173e0015098d5abd22c5bcb174062e6f56f9676e680a1866ba2a89f6eb63; replacement 1931B SHA 9f4f8e6ce1a5e458af9ad058689b062d15d64061009186aa3b68983fb81d583a. No actual source changes. Exact original:

```sylor
fn store_slit(s: StructLit, env: *map.StringMap[i32], decls: *DeclLookup, eff: map.StringMap[i32], src: []u8, file: []u8) i32 {
    let acc: i32 = 0;
    let i: i32 = 0;
    while (i < len[FieldInit](s.fields)) {
        let fi: FieldInit = get[FieldInit](s.fields, i);
        acc = acc + store_expr(fi.val, env, decls, eff, src, file);
        let feff: []u8 = struct_field_eff(decls, s.sname, fi.name);
        let forb: i32 = row_forbidden(feff);
        if (forb != 0) {
            acc = acc + contract_check(_zag_str_concat("field `", _zag_str_concat(s.sname, _zag_str_concat(".", _zag_str_concat(fi.name, "` stores a value that breaks its effect contract")))), forb, val_eff(fi.val, env, decls, eff), src, file);
        }
        i = i + 1;
    }
    return acc;
}
```

Exact proposed replacement (inert; independently review syntax/ownership/full native gate before even loading into compiler):

```sylor
// Inert proposal: a literal can have no field-store effect obligations
// when every row in its already selected declaration is empty. This
// does not classify a callable as pure or replace type/ownership checks.
fn store_slit_empty_rows(dn: *Node, initializer_count: i32) bool {
    if (initializer_count < 2) { return false; }
    return switch (dn.*) {
        .struct_ => |s| {
            let n: i32 = len[Param](s.fields);
            if (n < 0 || n > initializer_count) { return false; }
            let j: i32 = 0;
            while (j < n) {
                let field: Param = get[Param](s.fields, j);
                if (field.eff.len != 0) { return false; }
                j = j + 1;
            }
            return true;
        }
        else => false,
    };
}

fn store_slit(s: StructLit, env: *map.StringMap[i32], decls: *DeclLookup, eff: map.StringMap[i32], src: []u8, file: []u8) i32 {
    let acc: i32 = 0;
    let i: i32 = 0;
    let si: i32 = 0 - 1;
    let empty_rows: bool = false;
    while (i < len[FieldInit](s.fields)) {
        let fi: FieldInit = get[FieldInit](s.fields, i);
        acc = acc + store_expr(fi.val, env, decls, eff, src, file);
        if (i == 0) {
            si = find_struct(decls, s.sname);
            if (si >= 0 && len[FieldInit](s.fields) >= 2) {
                empty_rows = store_slit_empty_rows(decls.*.nodes.data[si], len[FieldInit](s.fields));
            }
        }
        if (si >= 0 && !empty_rows) {
            let feff: []u8 = sfeff(decls.*.nodes.data[si], fi.name);
            let forb: i32 = row_forbidden(feff);
            if (forb != 0) {
                acc = acc + contract_check(_zag_str_concat("field `", _zag_str_concat(s.sname, _zag_str_concat(".", _zag_str_concat(fi.name, "` stores a value that breaks its effect contract")))), forb, val_eff(fi.val, env, decls, eff), src, file);
            }
        }
        i = i + 1;
    }
    return acc;
}
```

## Falsifiable ordinary correctness controls (authored source only)
Use actual existing examples/voice_struct.syl blob987521a548cf29e574ea288013ffe0e84e3ae111 and examples/voice_struct_bad.syl blobd674b658aa83f6587725cbe7f2186b13189930b1. They exercise actual @realtime fn field row at construction, good softclip and bad fancyOp. Existing effect-witness diagnostics must stay same (official scoped run_effect_witness.sh uses --no-analyze for its independent diagnostic scope, not a substitute or workaround for current strict gate; do not run its lighter path to claim strict admission). In ordinary full authorized compiler checks, retain actual original stdout/stderr, statuses and emitted program bytes for admitted inputs and exact rejection/diagnostic order and no artifact for denied inputs; no weakening or scope workaround. If earlier typed/ownership gate rejects any proposed negative first, do not relabel that as proof of inner contract behavior. The same original normal strict source must actually reach the intended semantic assertion.

Proposed positive nested fixture, deliberately first scalar field then second nested contract-bearing child, 284B LF SHA9930f65f29ae187eb1c71aaa263781385b953fea14f61d3e6094d2a0ab6c25d6 (not compiled, expected successful semantics return7 only if genuine ordinary authority accepts):

```sylor
struct Inner {
    op: fn(i32) i32 @realtime,
    mark: i32
}
struct Outer {
    prefix: i32,
    child: Inner
}
fn quiet(x: i32) i32 @realtime { return x + 1; }
fn main() i32 {
    let v: Outer = Outer{ .prefix = 7, .child = Inner{ .mark = 4, .op = quiet } };
    return v.prefix;
}
```

Proposed negative fixture changes only actual callback behavior and binding; 288B LF SHAfddbe218e82f16fc32a997bb02f2dc79274fc610dfbc2e370a698b9aa7e39134. Outer two empty rows would certify after prefix, second child must still reach inner annotated field contract. Expect original/candidate same actual E0007 if reached, not silent acceptance; print_i32 is IO and @realtime forbids IO. No ownership bypass or execution request.

```sylor
struct Inner {
    op: fn(i32) i32 @realtime,
    mark: i32
}
struct Outer {
    prefix: i32,
    child: Inner
}
fn noisy(x: i32) i32 { print_i32(x); return x + 1; }
fn main() i32 {
    let v: Outer = Outer{ .prefix = 7, .child = Inner{ .mark = 4, .op = noisy } };
    return v.prefix;
}
```

Separate inert data-only projection cases to compare same ordered diagnostic masks and nested visitation trace. These are not compiler admission or malformed-program permission:
- D rows [(a,""),(b,"")], q=[b,a]; cert true, outer row masks [0,0], source visitation b,a unchanged.
- D same, q=[missing,b,a,a]; cert true, masks all0; ordinary typed authority separately rejects illegal/duplicate initializer as applicable. Do not invoke a restricted build with malformed AST.
- D [(a,""),(a,"@realtime")], q=[a,x]; false cert; first-match semantics empty, unknown empty. Reverse duplicate rows gives first annotation mask1005, not an arbitrary later row. Pure data model only; real duplicate/typed gates unchanged.
- D [(a,"@total"),(b,""),(c,"@noalloc")], q=[c,b,a]; false cert, masks [1,0,2] exact; field stores and children same order, independently vary payload0 and forbidden bits to test actual contract decisions.
- D [(a,"!e"),(b,"")], q=[b,a]; false certificate despite current mask0; exact original rows still read. Empty callable rows can still impose conservative full-universe effects on later calls; use existing effect call controls for that distinct authority.
- D wide (85 fields), q single or fewer than n; no prepass, exact original sfeff. D empty/missing/nonstruct and initializer empty/single; no extra declaration-row prepass or new semantic work; additional branch instructions remain possible and no new authority. All cases require actual per-row original outcome against candidate, not only total counts or matching checksum.

## Future matched method and acceptance HOLD
1. Current strict native source/purity/inventory gate must genuinely pass through existing official authority on exact ordinary source and known compiler/host before executing anything. No use of an older seed, alternate compiler, removed research, disabled analyzer/purity, VM workaround, or earlier focused receipt as current native proof. Preserve all protected ordinary semantic gate suites and diagnostics. Source-only report allowed; no actual run or activation now.
2. For later approved work, exact baseline/candidate built from same original authoritative compiler generation and source with only above substitution. Same ordinary flags, hardware, compiler target, optimization layer, source/import closure, cache policy and analysis strictness. Compare generated outputs for the SAME unchanged workload or original own-source snapshot across both compilers; compiler binaries with different implementation source should not be compared for exact bytes as if identical source. Preserve exact source/diagnostic streams, exit statuses, accepted/rejected artifacts, and actual typed/program behavior across wide and narrow, positive/negative, annotated/unannotated/nested, missing/duplicate refusals, callback/closure/store/assignment/import and every original protected corpus. Independent trace/counters around actual compiler phase should demonstrate same visitation and selected declaration identities and exact removed name/lookup work; measure only if invariants are proven. Existing front.effects timing checkpoint common front-end includes analyze+report; measure phase plus actual total compilation and separately attributable operation counts. A/A stability with alternating randomized A/B paired runs, same device/thermal conditions and no hidden source filtering. Do not claim a recursive G2/G3 speedup without a genuine same-source generation chain and correct full strict gates.
3. Matched independent algorithm controls in optimized C17 and C++20 (same compiler/toolchain target, -O3 -march=native -fno-lto, exact arithmetic, same field pointer+byte length+row representation, same source-order input/output and identical complete mask/event trace). Implement both original first-match per-field and one exact all-empty certificate algorithms in EACH language; feed actual extracted Cg and ACg names+rows at runtime plus independent adversarial rows, dense/sparse/nested and annotated corpus. Prevent compile-time constant-folding of entire input via identical external test record, verify actual emitted work/disassembly and outputs, not volatile or handicapped C/C++. The C/C++ optimized implementations are fair controls of this work-removal mechanism, NOT a claim that GCC/Clang compiles Sylor's effect language nor that Sylor beats them generally. No mismatched precision or approximate semantics. If optimized C/C++ already remove equivalent work, report that candidly. Use measured time/allocations only after same outcome; preserve no measured performance regression on annotated/sparse/single/opposite source paths before considering efficiency. Zero new allocations/persistent certificate state is the source prediction, not a runtime receipt.
4. Current result is a falsifiable mathematical/semantic equivalence and actual conditional compiler-self-source census, not source activation, full native result or blanket speed claim. No repo write, runtime, timing or benchmark occurred.
