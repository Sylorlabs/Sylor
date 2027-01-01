# Archimedes remaining strict emitter diagnostics: ownership and value truth

Status: source-only research. Actual prior strict emitter 61 and driver 1 were RED. The prior accepted temporary cleanup addresses 34 emitter allocations + one driver path allocation but is not compiled. This proposal addresses the next 13 reported emitter diagnostics by actual ownership/index/type/loop reasoning, leaving the remaining 14 expression-return sites explicitly HOLD pending stack/type design and independent review. No strict-pass, native/Wasm output or SDK/default claim.

Exact sequential candidate recipe: the exact embedded JSON recipe below (24,435B, 45 unique old→new source replacements). Hosted in-memory verification applied prior accepted cleanup by all uniquely matched old hunk contexts to pinned stock wasm.syl fb5157cacb0a87b0af53dff38a143276ab5f7429, then all 45 replacements matched exactly once in order. This stock+cleanup model is NOT the V3 sqrt source; recipient must apply the exact recipe to actual reviewed V3+cleanup and stop on any source-context mismatch instead of replacing a file with the stock model. Target is source-only, no toolchain write. The 18 cleaned dot-prefix sites each became an owned-name constructor, along with existing .len and literal name constructor. Source scan now finds exactly the 14 remaining originally ignored w_lower_expr returns, not the original 23 discarded value/index returns (static source count, UNKNOWN actual analyzer result).

## 13 reported sites addressed by source candidate, pending review/real tests

- 3 L0010 in w_bind_flat_param (tag_slot, two fslot): actual leak/lifetime ambiguity, not an analyzer-only nuisance. wasm stock 1176–1198 wl_add retains the slice by value; wl_find/wl_ty read by name. w_end_bindings 1860–1869 overwrites names while retaining types and slot indexes. A name ownership bit tied only to live slot visibility is insufficient if aliases in WBinding or generated literal/lookup names exist. New WLocals.owned_names ledger owns exactly one fresh allocation from each explicit w_owned_dot_name/w_fresh_lit_name constructor. Every call allocates a distinct result with runtime concat; inner prefix/int formatting is freed once after result copy. Actual result is transferred into WOwnedName struct; callers only borrow returned slice. Never register/final-free AST names, literals (including "__sw_res"), arm.cap, or borrowed caller slices. There is no dedup by equal text (distinct allocation identity even if names equal). All 18 dot sites and .len + literal result classified explicitly, including ephemeral lookup names retained to function end (bounded by function source/lowering complexity, not an optimization/peak-memory claim). At function end after final name consumers and code bytes formed, release env/slot arrays then each ledger owner exactly once and ledger backing storage. Error path after block lowering disposes partial body, cleanup array, aliases and owners; no later function lowered after m.err>0. No new analyzer suppressions; strict analyzer actually recognizes an allocation escaping through a struct field (analyze.syl 329–335), here that escape really is to a structured owner with terminal release. Existing analyzer is not path-sensitive, so native/strict tests still mandatory.

- 4 A0102 ignored wl_add return: the sole w_bind_flat_param caller w_lower_fn initializes loc.next=wasm_pi=0. wl_add returns old next and increments exactly once (wasm stock 1185–1189). The four assignments now derive wasm_idx=actual slot+1, rather than independent counter increment. Exact final flat_param_count == loc.next == loc.slots.len check before body lowering, refusal + release if violated. w_flatten_pty (584–625) uses matching union tag/field and struct field traversal; test flattened parameter signature/ordinal parity, all scalar, empty/multiple fields, mixed aggregate, shadow names. Do not treat ordinal 0 as failure or add unused let.

- 4 A0102 registration returns: wm_register_import/fn return actual indexes, not statuses (1251–1269), existing names are returned regardless of type/kind. On initial print table require empty symbols/types/code/import counts, validate actual expected indices 0/1/2 and counts, not >0. Function collection checks duplicate name before registering (old same-name definition or defined print import could overwrite/skip a body), verifies actual fidx == prior import_count + code_fns.len and type/symbol/code counts each increment once. Fail before later lowering on invalid signature/m.err; no shifted ordinal or silent reuse. Existing later print call paths request the same three predeclared names; no new arbitrary import or ABI semantics. Their repeated lookup must still be tested (print_u64 initial signature "i64" and later request "u64" encode same Wasm physical i64, not exact source name). The allocated parameter arrays are copied synchronously into encoded type bytes by wm_add_type; release local containers after final use (pu retained through both registrations). Import order and export/code parity positive; collision with predeclared print name negative; duplicate functions cannot silently overwrite.

- 1 A0102 ignored w_emit_float_const return at stock387. Actual function emits f32 iff requested f32, else f64 (368–376). Every w_emit_float_expr caller already requests actual float destination; propagate m owner from callers, compare actual emitted tag with requested exact tag. If mismatch record wm_err, but return 1 ("handled") because bytes already emitted; returning 0 would cause fallback re-emission. Final erroneous module refused. No change normal bytes or literal parse policy. Unary literal branch retains same behavior. Positive f32/f64 and minus signed zero; mismatch path source-oriented negative, actual compiler/native needed.

- 1 A0101 inclusive wm_parse_exports scan (2152–2188): old short-circuit i==len before names[i] is safe if short-circuit lowered correctly; analyzer lacks this boundary proof. Extract validate-and-add helper returning 1/0, loop strictly i<len, process delimiter tokens, then always process final tail including empty input or trailing comma. Exact duplicate and missing/ambiguous public function diagnostic text/order and early return retained (including previously accepted prefix list). Empty leading, middle, trailing, duplicate, unknown/private/template/extern and valid comma sequence controls; no omission of malformed trailing token. This is an analyzer-boundary limitation with genuine equivalent structured implementation, not suppression.

## Remaining 14 A0102: exact known sites and truthful smaller follow-up

Actual w_lower_expr returns descriptive emitted type []u8, not a status; generic is_int_ty (stock110–115) accepts any nonfloat/nonempty/nonvoid type including aggregate or pointer, and wasm_val_ty defaults unknown to i32 (77–86). Therefore never "consume" return solely as a nonempty boolean; need prove emitted stack arity and representation. No source patch yet for these 14. Typed stack result becomes an explicit gate with m.err before/after; if expression already failed, do not emit dependent instructions/fallback fabricated value. wasm_finish_module returns empty on recorded err and entry exits1; new candidate also stops subsequent statements/functions and retains disposal. Fixture negative should leave zero Wasm artifact, exact diagnostic, no crash.

1. Branch/logical sites (5): short circuit left/right &&/|| at 1552/1556/1562 and if/while at 1944/1974. Source native x86 cg_lower_bin 2903–2942 and ARM64 2666–2689 evaluate left once, evaluate RHS conditionally, canonicalize final boolean to 0/1. Actual Wasm left feeds if directly, right returned raw (e.g. legal noncanonical scalar bool parameter value 2 gives && result2 rather than1), and i64 condition would feed wrong stack type. Add helper with exact recognized scalar tags i32/u32/bool (one i32), i64/u64 (one i64); for i64 nonzero use i64.eqz 0x50 then i32.eqz 0x45, for i32 condition control can directly consume raw (truthiness); logical RHS canonicalize two i32.eqz even bool from arbitrary external parameter. No extra operations in ordinary i32 if control, and conditional RHS must stay inside branch, not speculatively evaluate. Refuse unknown/void/slice/aggregate and float conditions absent semantic proof (native tests raw bits, signed-zero distinctions). Must check m.err after lower before emission. Holdout integer/bool noncanonical, signed negative, high64 bit, RHS counter/trap once/never, invalid void/aggregate, Wasm validation and exact native oracle. Do not claim general bool semantics from nominal tags alone.

2. w_store_struct_lit field result at 940 (1): old ignores actual w_lower_expr and recomputes w_type_of three times, which can contradict emitted tag (w_type_of true/false uses env lookup while w_lower_expr emits bool, etc.). Bind actual emitted tag once, compare with actual declared field type, refuse unknown field instead of default i32. For initial narrow scalar path admit exact i32/u32/bool/i64/u64/f32/f64 same type or explicit safe conversions from actual signed i32 to signed i64/f64/f32 (existing i32→f64→f32 exact rounding for i32), f32→f64, f64→f32. Do not infer unsigned/Ty aliases conversions; existing wo_i32_to_i64 172 and wo_i32_to_f64 183 are signed, so u32 high-bit can change value unless proven and explicit unsigned opcode. Don't use is_int_ty as proof for aggregate or unknown. Distinct tests actual emitted type vs prior guessed, i32 min/max, u32 high bit and unsigned refusal, f64→f32 and subnormal/double-round, unknown and nested aggregate refusal; use final Wasm validation. Keep exact same source field evaluation once and order. Nested aggregate support separate.

3. Unknown aggregate fallback discard sites at 1008 and 1801 (2): w_push_slit_flat and w_lower_expr .slit_ unknown fallback evaluate each field then single wo_drop regardless of void or flattened aggregate arity, fabricate i32 zero, return unknown sname. This is a real unverified semantics path, not a value-unused status. For initial qualified lane refuse unknown aggregate literal before attempting fallback (m.err + return, empty type in w_lower_expr), no artifact. Known aggregate calls keep existing route but check actual kind/name and flatten arity separately before a broader claim. No dropping void or multi-result with one drop. Tests known scalar-only flat struct/union vs unsupported unknown/nested/void-producing field and no artifact.

4. Numeric switch subject sites (2) at 873 statement and 1740 expression: old lowering repeats subject per tag, can repeat side effects, emits i32.eq on unknown/possibly i64 stack. Qualify actual emitted exact i32/u32/bool (one i32); evaluate exactly once before arms into explicit hidden numbered local (name empty no legal source identity; never resolve by name), then each tag uses wo_local_get. Verify parser/sema/native numeric switch subject once before promoting this semantic repair; no hidden source expression duplication. i64 or noninteger subject refuse initial lane instead of narrowing/truncating. Existing union/enum special path has separate incorrect unknown-subject defaults in expression (1733/1737) and statement path errors; no claim generic switch correctness. Also inspect branch fallthrough with no else (currently branch-to-end only when has_els==1). Require native/semantic oracle side-effect counter, no arms, duplicate/overlapping tags, else, missing match, union/enum, high-bit i64 refusal. No broad switch rewrite in current patch.

5. Switch expression arm/fallback results (4) at 1765/1767/1785/1787: old fixed res_slot i32, w_type_of switch returns i32 (1105). Extract helper to lower exactly one arm expression (estmt expression or actual expression node), preserve defer/prefix refusal and exact m.err check. Accept only physical one-i32 exact admitted tags for this existing i32 result contract; do not fake f32/f64/i64/void/aggregate as i32, do not broaden typed result inference. If branch is missing a value/has unknown tag, record error before local.set. Empty/missing-else legacy zero is not a proof of exhaustiveness, separately validate with sema/native oracle or refuse unsupported shape rather than invent result. Proper future typed switch result can use semantic type authority to choose correct slot and verify all arms, not hardcode. Holdout bool/u32/i32, f64/i64/void/aggregate refusal, multi-statement/defer/missing result, once-selected branch and Wasm validation. If root wants source next, implement this narrow admitted stack lane separately with independent review.

No actual source writes/build/compiler execution, Mac/Cloud attachment, push, or user browser. No strict-pass claim. Before any native strict rerun: apply exact candidate recipe to V3+cleanup in memory, verify all 45 sequential unique anchors and final source fingerprint; independent ownership/index source review; then separate 14 typed-stack lane review. No real diagnostic elimination until actual strict results. 


## Independent source review — ACCEPT research only
Exact actual parent reconstructed from pinned stock blob fb5157cacb0a87b0af53dff38a143276ab5f7429, reviewed V3 patch SHA256 e003c258e52df86a315396197371e355f6ca86413b8ef9d83aaf285ad2685c41 (3 unique hunks), then cleanup SHA256 0fd51e3774028d0a4ed07ba476707362cf37d26ebcb46dd03715278e7fabbef3 (33 Wasm hunks). Exact V3 SHA256 8bcba89101431d6ecd37ec759c45803f68fea34ac6c6d0f9882a5ada936727cc, exact cleanup parent SHA256 6c6ec6a3f630ddb1df4fcd9938d9c3f98456a33c3731b477ab3327d84d28c17d (97,950 bytes). All 45 replacements applied uniquely in memory; candidate 99,143 bytes, SHA256 d489e7cb3c8e50da3ef4823af584e95d7bf8ee73a1da5f23cab88ab77fc0b640. Reviewed actual generated-name allocation/free paths, ArrayList backing ownership, registration ordinal/cardinality, one-time emitted float tag, and export delimiter handling. Hosted independent model matched 58,821 export sequences and 4,160 unique registration events, with two old collision falsifiers. Duplicate names after import flattening may be otherwise legitimate in Sylor; this name-only Wasm backend cannot safely support the shape and must fail closed rather than silently reuse/overwrite an index. No language-wide duplicate-invalid claim. Fourteen ignored expression returns remain; no actual strict check, compiled output, runtime performance, or default change. The candidate does not assert whole-module leak freedom. Strict gate remains mandatory.

## Exact inert recipe
```json
{
  "schema": "exact-unique-replacement-v1",
  "target": "zag-poc/selfhost/native/wasm.syl",
  "sourceBase": "Pinned public 2110a4 stock + exact strict cleanup applied by uniquely matching old hunk contexts; intended target actual reviewed V3 sqrt + strict cleanup. Every old string must match exactly once sequentially. Stop on any mismatch, do not guess. Never replace entire stock model.",
  "scope": "research source only, not actual strict compilation",
  "edits": [
    {
      "label": "own generated dotted name (exact allocation, no borrowed input)",
      "old": "        let w_owned_prefix_687: []u8 = _zag_str_concat(pname, \".\");\n        let tag_slot: []u8 = _zag_str_concat(w_owned_prefix_687, \"tag\");\n        _zag_str_free(w_owned_prefix_687);",
      "next": "        let tag_slot: []u8 = w_owned_dot_name(loc, pname, \"tag\");"
    },
    {
      "label": "own generated dotted name (exact allocation, no borrowed input)",
      "old": "                            let w_owned_prefix_698: []u8 = _zag_str_concat(pname, \".\");\n                            let fslot: []u8 = _zag_str_concat(w_owned_prefix_698, fp.name);\n                            _zag_str_free(w_owned_prefix_698);",
      "next": "                            let fslot: []u8 = w_owned_dot_name(loc, pname, fp.name);"
    },
    {
      "label": "own generated dotted name (exact allocation, no borrowed input)",
      "old": "                            let w_owned_prefix_721: []u8 = _zag_str_concat(pname, \".\");\n                            let fslot: []u8 = _zag_str_concat(w_owned_prefix_721, fp.name);\n                            _zag_str_free(w_owned_prefix_721);",
      "next": "                            let fslot: []u8 = w_owned_dot_name(loc, pname, fp.name);"
    },
    {
      "label": "own generated dotted name (exact allocation, no borrowed input)",
      "old": "    let w_owned_prefix_741: []u8 = _zag_str_concat(name, \".\");\n    let tag_slot: []u8 = _zag_str_concat(w_owned_prefix_741, \"tag\");\n    _zag_str_free(w_owned_prefix_741);",
      "next": "    let tag_slot: []u8 = w_owned_dot_name(loc, name, \"tag\");"
    },
    {
      "label": "own generated dotted name (exact allocation, no borrowed input)",
      "old": "                        let w_owned_prefix_753: []u8 = _zag_str_concat(name, \".\");\n                        let fslot: []u8 = _zag_str_concat(w_owned_prefix_753, fp.name);\n                        _zag_str_free(w_owned_prefix_753);",
      "next": "                        let fslot: []u8 = w_owned_dot_name(loc, name, fp.name);"
    },
    {
      "label": "own generated dotted name (exact allocation, no borrowed input)",
      "old": "                        let w_owned_prefix_776: []u8 = _zag_str_concat(name, \".\");\n                        let fslot: []u8 = _zag_str_concat(w_owned_prefix_776, fp.name);\n                        _zag_str_free(w_owned_prefix_776);",
      "next": "                        let fslot: []u8 = w_owned_dot_name(loc, name, fp.name);"
    },
    {
      "label": "own generated dotted name (exact allocation, no borrowed input)",
      "old": "                let w_owned_prefix_864: []u8 = _zag_str_concat(subj_name, \".\");\n                let tag_slot: []u8 = _zag_str_concat(w_owned_prefix_864, \"tag\");\n                _zag_str_free(w_owned_prefix_864);",
      "next": "                let tag_slot: []u8 = w_owned_dot_name(loc, subj_name, \"tag\");"
    },
    {
      "label": "own generated dotted name (exact allocation, no borrowed input)",
      "old": "                let w_owned_prefix_885: []u8 = _zag_str_concat(subj_name, \".\");\n                let src_slot: []u8 = _zag_str_concat(w_owned_prefix_885, vtag);\n                _zag_str_free(w_owned_prefix_885);",
      "next": "                let src_slot: []u8 = w_owned_dot_name(loc, subj_name, vtag);"
    },
    {
      "label": "own generated dotted name (exact allocation, no borrowed input)",
      "old": "        let w_owned_prefix_921: []u8 = _zag_str_concat(lname, \".\");\n        let tag_slot: []u8 = _zag_str_concat(w_owned_prefix_921, \"tag\");\n        _zag_str_free(w_owned_prefix_921);",
      "next": "        let tag_slot: []u8 = w_owned_dot_name(loc, lname, \"tag\");"
    },
    {
      "label": "own generated dotted name (exact allocation, no borrowed input)",
      "old": "        let w_owned_prefix_930: []u8 = _zag_str_concat(lname, \".\");\n        let vslot: []u8 = _zag_str_concat(w_owned_prefix_930, fin.name);\n        _zag_str_free(w_owned_prefix_930);",
      "next": "        let vslot: []u8 = w_owned_dot_name(loc, lname, fin.name);"
    },
    {
      "label": "own generated dotted name (exact allocation, no borrowed input)",
      "old": "        let w_owned_prefix_957: []u8 = _zag_str_concat(lname, \".\");\n        let slot: []u8 = _zag_str_concat(w_owned_prefix_957, fin.name);\n        _zag_str_free(w_owned_prefix_957);",
      "next": "        let slot: []u8 = w_owned_dot_name(loc, lname, fin.name);"
    },
    {
      "label": "own generated dotted name (exact allocation, no borrowed input)",
      "old": "                            let w_owned_prefix_978: []u8 = _zag_str_concat(lname, \".\");\n                            let path: []u8 = _zag_str_concat(w_owned_prefix_978, p.name);\n                            _zag_str_free(w_owned_prefix_978);",
      "next": "                            let path: []u8 = w_owned_dot_name(loc, lname, p.name);"
    },
    {
      "label": "own generated dotted name (exact allocation, no borrowed input)",
      "old": "    let w_owned_prefix_1031: []u8 = _zag_str_concat(lname, \".\");\n    let tag_slot: []u8 = _zag_str_concat(w_owned_prefix_1031, \"tag\");\n    _zag_str_free(w_owned_prefix_1031);",
      "next": "    let tag_slot: []u8 = w_owned_dot_name(loc, lname, \"tag\");"
    },
    {
      "label": "own generated dotted name (exact allocation, no borrowed input)",
      "old": "                        let w_owned_prefix_1043: []u8 = _zag_str_concat(lname, \".\");\n                        let fslot: []u8 = _zag_str_concat(w_owned_prefix_1043, fp.name);\n                        _zag_str_free(w_owned_prefix_1043);",
      "next": "                        let fslot: []u8 = w_owned_dot_name(loc, lname, fp.name);"
    },
    {
      "label": "own generated dotted name (exact allocation, no borrowed input)",
      "old": "                    let w_owned_prefix_1856: []u8 = _zag_str_concat(x.name, \".\");\n                    let fname: []u8 = _zag_str_concat(w_owned_prefix_1856, f.fname);\n                    _zag_str_free(w_owned_prefix_1856);",
      "next": "                    let fname: []u8 = w_owned_dot_name(loc, x.name, f.fname);"
    },
    {
      "label": "own generated dotted name (exact allocation, no borrowed input)",
      "old": "                        let w_owned_prefix_1889: []u8 = _zag_str_concat(subj_name, \".\");\n                        let tag_slot: []u8 = _zag_str_concat(w_owned_prefix_1889, \"tag\");\n                        _zag_str_free(w_owned_prefix_1889);",
      "next": "                        let tag_slot: []u8 = w_owned_dot_name(loc, subj_name, \"tag\");"
    },
    {
      "label": "own generated dotted name (exact allocation, no borrowed input)",
      "old": "                        let w_owned_prefix_1908: []u8 = _zag_str_concat(subj_name, \".\");\n                        let src_slot: []u8 = _zag_str_concat(w_owned_prefix_1908, vtag);\n                        _zag_str_free(w_owned_prefix_1908);",
      "next": "                        let src_slot: []u8 = w_owned_dot_name(loc, subj_name, vtag);"
    },
    {
      "label": "own generated dotted name (exact allocation, no borrowed input)",
      "old": "                            let w_owned_prefix_2060: []u8 = _zag_str_concat(l.name, \".\");\n                            let slot: []u8 = _zag_str_concat(w_owned_prefix_2060, fin.name);\n                            _zag_str_free(w_owned_prefix_2060);",
      "next": "                            let slot: []u8 = w_owned_dot_name(loc, l.name, fin.name);"
    },
    {
      "label": "own generated slice-length name",
      "old": "    let name: []u8 = _zag_str_concat(l.name, \".len\");",
      "next": "    let name: []u8 = w_owned_dot_name(loc, l.name, \"len\");"
    },
    {
      "label": "function-local generated ownership ledger",
      "old": "struct WSlot { name: []u8, ty: []u8, idx: i32 }\n\nstruct WLocals {\n    slots: ArrayList[WSlot]",
      "next": "struct WSlot { name: []u8, ty: []u8, idx: i32 }\n// Every entry owns one separate runtime allocation. Env/slots borrow these\n// slices until function lowering ends, including lexically hidden slots.\nstruct WOwnedName { name: []u8 }\n\nstruct WLocals {\n    slots: ArrayList[WSlot]\n    owned_names: ArrayList[WOwnedName]"
    },
    {
      "label": "construct once and release only exact owners after all lexical aliases",
      "old": "fn w_fresh_lit_name(loc: *WLocals) []u8 {\n    let n: i32 = loc.*.lit_n;\n    loc.*.lit_n = loc.*.lit_n + 1;\n    let number: []u8 = _zag_i64_to_str(n as i64);\n    let result: []u8 = _zag_str_concat(\"__lit\", number);\n    _zag_str_free(number);\n    return result;\n}",
      "next": "// Only these constructors register owned buffers. Each concat allocates a\n// fresh independent buffer. No caller may register or free the borrowed result.\nfn w_owned_dot_name(loc: *WLocals, base: []u8, member: []u8) []u8 {\n    let prefix: []u8 = _zag_str_concat(base, \".\");\n    let result: []u8 = _zag_str_concat(prefix, member);\n    _zag_str_free(prefix);\n    push[WOwnedName](&loc.*.owned_names, WOwnedName{ .name = result });\n    return result;\n}\n\nfn w_fresh_lit_name(loc: *WLocals) []u8 {\n    let n: i32 = loc.*.lit_n;\n    loc.*.lit_n = loc.*.lit_n + 1;\n    let number: []u8 = _zag_i64_to_str(n as i64);\n    let result: []u8 = _zag_str_concat(\"__lit\", number);\n    _zag_str_free(number);\n    push[WOwnedName](&loc.*.owned_names, WOwnedName{ .name = result });\n    return result;\n}\n\nfn w_release_owned_names(loc: *WLocals) void {\n    let i: i32 = 0;\n    while (i < loc.*.owned_names.len) {\n        let entry: WOwnedName = get[WOwnedName](loc.*.owned_names, i);\n        _zag_str_free(entry.name);\n        i = i + 1;\n    }\n    free[WOwnedName](&loc.*.owned_names);\n}"
    },
    {
      "label": "initialize owner ledger per function",
      "old": "        .slots = make[WSlot](8), .next = 0, .lit_n = 0,",
      "next": "        .slots = make[WSlot](8), .owned_names = make[WOwnedName](8), .next = 0, .lit_n = 0,"
    },
    {
      "label": "release lexical alias arrays before exact generated owners",
      "old": "    set[ArrayList[u8]](&m.*.code_fns, code_idx, fn_code);\n}",
      "next": "    set[ArrayList[u8]](&m.*.code_fns, code_idx, fn_code);\n    // The module owns bytecode only; no name pointer escapes this function.\n    free[WBinding](&env);\n    free[WSlot](&loc.slots);\n    w_release_owned_names(&loc);\n}"
    },
    {
      "label": "consume actual slot ordinal, not a fake success",
      "old": "        wl_add(loc, tag_slot, \"i32\");\n        wasm_idx.* = wasm_idx.* + 1;",
      "next": "        wasm_idx.* = wl_add(loc, tag_slot, \"i32\") + 1;"
    },
    {
      "label": "consume union field slot index",
      "old": "let fp: Param = get[Param](u.fields, j);\n                            let fslot: []u8 = w_owned_dot_name(loc, pname, fp.name);\n                            wl_add(loc, fslot, fp.pty);\n                            wasm_idx.* = wasm_idx.* + 1;",
      "next": "let fp: Param = get[Param](u.fields, j);\n                            let fslot: []u8 = w_owned_dot_name(loc, pname, fp.name);\n                            wasm_idx.* = wl_add(loc, fslot, fp.pty) + 1;"
    },
    {
      "label": "consume struct field slot index",
      "old": "let fp: Param = get[Param](s.fields, j);\n                            let fslot: []u8 = w_owned_dot_name(loc, pname, fp.name);\n                            wl_add(loc, fslot, fp.pty);\n                            wasm_idx.* = wasm_idx.* + 1;",
      "next": "let fp: Param = get[Param](s.fields, j);\n                            let fslot: []u8 = w_owned_dot_name(loc, pname, fp.name);\n                            wasm_idx.* = wl_add(loc, fslot, fp.pty) + 1;"
    },
    {
      "label": "consume actual slot ordinal, not a fake success",
      "old": "    wl_add(loc, pname, pty);\n    wasm_idx.* = wasm_idx.* + 1;",
      "next": "    wasm_idx.* = wl_add(loc, pname, pty) + 1;"
    },
    {
      "label": "explicit counter/slot invariant",
      "old": "    let flat_param_count: i32 = wasm_pi;\n\n    let body: ArrayList[u8] = make[u8](256);",
      "next": "    let flat_param_count: i32 = wasm_pi;\n    if (flat_param_count != loc.next || flat_param_count != loc.slots.len) {\n        wm_err(m, \"Wasm flat parameter slot index mismatch\");\n        free[ArrayList[u8]](&loc.cleanups);\n        free[WBinding](&env);\n        free[WSlot](&loc.slots);\n        w_release_owned_names(&loc);\n        return;\n    }\n\n    let body: ArrayList[u8] = make[u8](256);"
    },
    {
      "label": "float fast path error authority",
      "old": "fn w_emit_float_expr(buf: *ArrayList[u8], n: *Node, dst: []u8) i32 {",
      "next": "fn w_emit_float_expr(buf: *ArrayList[u8], n: *Node, dst: []u8, m: *WMod) i32 {"
    },
    {
      "label": "verify actual emitted tag, failure refuses module",
      "old": "                w_emit_float_const(buf, x.text, dst);\n                return 1;",
      "next": "                let emitted: []u8 = w_emit_float_const(buf, x.text, dst);\n                if (@strEq(emitted, dst) == 0) { wm_err(m, \"Wasm float literal destination mismatch\"); }\n                // Already emitted: never ask caller to emit the expression twice.\n                return 1;"
    },
    {
      "label": "pass error owner",
      "old": "w_emit_float_expr(buf, arg, pty)",
      "next": "w_emit_float_expr(buf, arg, pty, m)"
    },
    {
      "label": "pass error owner",
      "old": "w_emit_float_expr(buf, l.expr, ty)",
      "next": "w_emit_float_expr(buf, l.expr, ty, m)"
    },
    {
      "label": "pass error owner",
      "old": "w_emit_float_expr(buf, r.expr, rt)",
      "next": "w_emit_float_expr(buf, r.expr, rt, m)"
    },
    {
      "label": "stop on invalid print import registration",
      "old": "    if (m.*.exports.len == 0) { wm_register_print_imports(m); }",
      "next": "    if (m.*.exports.len == 0) { wm_register_print_imports(m); }\n    if (m.*.err > 0) { return; }"
    },
    {
      "label": "validate definition ordinal and prevent duplicate overwrite",
      "old": "                    wm_register_fn(m, f.name, ps, f.ret);",
      "next": "                    if (wm_find_sym(m, f.name) >= 0) { wm_err(m, \"duplicate Wasm function or import name\"); return; }\n                    let expected: i32 = m.*.import_count + m.*.code_fns.len;\n                    let previous_types: i32 = m.*.type_count;\n                    let previous_symbols: i32 = m.*.syms.len;\n                    let registered: i32 = wm_register_fn(m, f.name, ps, f.ret);\n                    if (registered != expected || m.*.code_fns.len + m.*.import_count != expected + 1 ||\n                        m.*.type_count != previous_types + 1 || m.*.syms.len != previous_symbols + 1) {\n                        wm_err(m, \"Wasm function registration index mismatch\"); return;\n                    }"
    },
    {
      "label": "consume actual known initial import ordinals",
      "old": "    wm_register_import(m, \"print_i32\", pi, \"void\");\n    let pu: ArrayList[[]u8] = make[[]u8](1);\n    push[[]u8](&pu, \"i64\");\n    wm_register_import(m, \"print_u64\", pu, \"void\");\n    wm_register_import(m, \"print_i64\", pu, \"void\");",
      "next": "    if (m.*.import_count != 0 || m.*.syms.len != 0 || m.*.code_fns.len != 0 || m.*.type_count != 0) {\n        wm_err(m, \"Wasm print imports require an empty symbol table\"); return;\n    }\n    let i32_idx: i32 = wm_register_import(m, \"print_i32\", pi, \"void\");\n    if (i32_idx != 0 || m.*.import_count != 1 || m.*.syms.len != 1 || m.*.type_count != 1) { wm_err(m, \"Wasm print_i32 registration index mismatch\"); return; }\n    let pu: ArrayList[[]u8] = make[[]u8](1);\n    push[[]u8](&pu, \"i64\");\n    let u64_idx: i32 = wm_register_import(m, \"print_u64\", pu, \"void\");\n    if (u64_idx != 1 || m.*.import_count != 2 || m.*.syms.len != 2 || m.*.type_count != 2) { wm_err(m, \"Wasm print_u64 registration index mismatch\"); return; }\n    let i64_idx: i32 = wm_register_import(m, \"print_i64\", pu, \"void\");\n    if (i64_idx != 2 || m.*.import_count != 3 || m.*.syms.len != 3 || m.*.type_count != 3) { wm_err(m, \"Wasm print_i64 registration index mismatch\"); return; }"
    },
    {
      "label": "disjoint in-bound scan and unconditional tail, same order and diagnostics",
      "old": "fn wm_parse_exports(m: *WMod, names: []u8) void {\n    let i: i32 = 0;\n    let start: i32 = 0;\n    while (i <= names.len) {\n        if (i == names.len || names[i] == ',') {\n            let name: []u8 = names[start..i];\n            let j: i32 = 0;\n            while (j < m.*.exports.len) {\n                if (@strEq(get[[]u8](m.*.exports, j), name)) {\n                    let w_diag_text_2319: []u8 = _zag_str_concat(\"duplicate Wasm export: \", name);\n                    wm_err(m, w_diag_text_2319);\n                    _zag_str_free(w_diag_text_2319);\n                    return;\n                }\n                j = j + 1;\n            }\n            let found: i32 = 0;\n            let k: i32 = 0;\n            while (k < m.*.decls.len) {\n                switch (get[*Node](m.*.decls, k).*) {\n                    .fn_decl => |f| {\n                        if (@strEq(f.name, name) && f.is_pub == 1 && f.is_extern == 0 && f.tparams.len == 0) {\n                            found = found + 1;\n                        }\n                    }\n                    else => { }\n                }\n                k = k + 1;\n            }\n            if (found != 1) {\n                let w_diag_text_2338: []u8 = _zag_str_concat(\"expected one defined public function for Wasm export: \", name);\n                wm_err(m, w_diag_text_2338);\n                _zag_str_free(w_diag_text_2338);\n                return;\n            }\n            push[[]u8](&m.*.exports, name);\n            start = i + 1;\n        }\n        i = i + 1;\n    }\n}",
      "next": "fn wm_parse_export_one(m: *WMod, name: []u8) i32 {\n    let j: i32 = 0;\n    while (j < m.*.exports.len) {\n        if (@strEq(get[[]u8](m.*.exports, j), name)) {\n            let w_diag_text_2319: []u8 = _zag_str_concat(\"duplicate Wasm export: \", name);\n            wm_err(m, w_diag_text_2319);\n            _zag_str_free(w_diag_text_2319);\n            return 0;\n        }\n        j = j + 1;\n    }\n    let found: i32 = 0;\n    let k: i32 = 0;\n    while (k < m.*.decls.len) {\n        switch (get[*Node](m.*.decls, k).*) {\n            .fn_decl => |f| {\n                if (@strEq(f.name, name) && f.is_pub == 1 && f.is_extern == 0 && f.tparams.len == 0) {\n                    found = found + 1;\n                }\n            }\n            else => { }\n        }\n        k = k + 1;\n    }\n    if (found != 1) {\n        let w_diag_text_2338: []u8 = _zag_str_concat(\"expected one defined public function for Wasm export: \", name);\n        wm_err(m, w_diag_text_2338);\n        _zag_str_free(w_diag_text_2338);\n        return 0;\n    }\n    push[[]u8](&m.*.exports, name);\n    return 1;\n}\n\nfn wm_parse_exports(m: *WMod, names: []u8) void {\n    let i: i32 = 0;\n    let start: i32 = 0;\n    while (i < names.len) {\n        if (names[i] == ',') {\n            if (wm_parse_export_one(m, names[start..i]) == 0) { return; }\n            start = i + 1;\n        }\n        i = i + 1;\n    }\n    // Always process the tail, including the original empty/trailing token.\n    if (wm_parse_export_one(m, names[start..names.len]) == 0) { return; }\n}"
    },
    {
      "label": "stop lowering subsequent statements after recorded failure; retain disposal",
      "old": "    while (i < len[*Node](body)) {\n        w_lower_stmt(buf, get[*Node](body, i), env, loc, m);\n        i = i + 1;\n    }\n    w_emit_cleanups(buf, loc, cleanup_base);",
      "next": "    while (i < len[*Node](body) && m.*.err == 0) {\n        w_lower_stmt(buf, get[*Node](body, i), env, loc, m);\n        i = i + 1;\n    }\n    // Failed lowering never emits an artifact, but still disposes every\n    // compiler-owned cleanup buffer and ends lexical visibility below.\n    if (m.*.err == 0) { w_emit_cleanups(buf, loc, cleanup_base); }"
    },
    {
      "label": "failed function discards partial bytes and owner ledger",
      "old": "    w_lower_block(&body, f.body, &env, &loc, m);\n    free[ArrayList[u8]](&loc.cleanups);\n    // A void-typed",
      "next": "    w_lower_block(&body, f.body, &env, &loc, m);\n    free[ArrayList[u8]](&loc.cleanups);\n    if (m.*.err > 0) {\n        free[u8](&body);\n        free[WBinding](&env);\n        free[WSlot](&loc.slots);\n        w_release_owned_names(&loc);\n        return;\n    }\n    // A void-typed"
    },
    {
      "label": "reject unsupported signature or duplicate before flatten/register",
      "old": "                    if (m.*.exports.len > 0) { wm_check_signature(m, f); }\n                    let ps:",
      "next": "                    if (m.*.exports.len > 0) { wm_check_signature(m, f); }\n                    if (m.*.err > 0) { return; }\n                    if (wm_find_sym(m, f.name) >= 0) { wm_err(m, \"duplicate Wasm function or import name\"); return; }\n                    let ps:"
    },
    {
      "label": "remove duplicate check after allocation",
      "old": "                    if (wm_find_sym(m, f.name) >= 0) { wm_err(m, \"duplicate Wasm function or import name\"); return; }\n                    let expected: i32",
      "next": "                    let expected: i32"
    },
    {
      "label": "release owned flatten signature container after registration",
      "old": "                    let registered: i32 = wm_register_fn(m, f.name, ps, f.ret);\n                    if (registered != expected",
      "next": "                    let registered: i32 = wm_register_fn(m, f.name, ps, f.ret);\n                    // wm_add_type copied encoded bytes; it retains no parameter array.\n                    free[[]u8](&ps);\n                    if (registered != expected"
    },
    {
      "label": "stop next function lowering after failure",
      "old": "                    w_lower_fn(m, f);\n                }",
      "next": "                    w_lower_fn(m, f);\n                    if (m.*.err > 0) { return; }\n                }"
    },
    {
      "label": "validate empty before allocation, release copied type container",
      "old": "fn wm_register_print_imports(m: *WMod) void {\n    let pi: ArrayList[[]u8] = make[[]u8](1);\n    push[[]u8](&pi, \"i32\");\n    if (m.*.import_count != 0 || m.*.syms.len != 0 || m.*.code_fns.len != 0 || m.*.type_count != 0) {\n        wm_err(m, \"Wasm print imports require an empty symbol table\"); return;\n    }\n    let i32_idx: i32 = wm_register_import(m, \"print_i32\", pi, \"void\");",
      "next": "fn wm_register_print_imports(m: *WMod) void {\n    if (m.*.import_count != 0 || m.*.syms.len != 0 || m.*.code_fns.len != 0 || m.*.type_count != 0) {\n        wm_err(m, \"Wasm print imports require an empty symbol table\"); return;\n    }\n    let pi: ArrayList[[]u8] = make[[]u8](1);\n    push[[]u8](&pi, \"i32\");\n    let i32_idx: i32 = wm_register_import(m, \"print_i32\", pi, \"void\");\n    free[[]u8](&pi);"
    },
    {
      "label": "release shared copied parameter array on every exit",
      "old": "    if (u64_idx != 1 || m.*.import_count != 2 || m.*.syms.len != 2 || m.*.type_count != 2) { wm_err(m, \"Wasm print_u64 registration index mismatch\"); return; }\n    let i64_idx: i32 = wm_register_import(m, \"print_i64\", pu, \"void\");",
      "next": "    if (u64_idx != 1 || m.*.import_count != 2 || m.*.syms.len != 2 || m.*.type_count != 2) { free[[]u8](&pu); wm_err(m, \"Wasm print_u64 registration index mismatch\"); return; }\n    let i64_idx: i32 = wm_register_import(m, \"print_i64\", pu, \"void\");\n    free[[]u8](&pu);"
    }
  ]
}

```
