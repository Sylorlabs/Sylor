# Actual Archimedes focused strict source failure and lifetime cleanup proposal

Status: actual strict checks RED, research-only delta proposed but not applied/compiled. Do not bypass strict. Prior full strict build (427 issues, all reported root znc.syl locations) remains RED independently. No baseline strict control, no claim old compiler passed strict or all warnings existed before sqrt patch; source comparison shows named affected functions outside three sqrt insertion anchors. No Wasm output, op159/execution claim, active compiler/default/SDK changes.

## Public-safe receipt
Implementation tree 2110a4db86f40283288413acac94d72b6c060674 matches d31215e9a68c29f5d7f5b1419b02af9c0c073eed outside research-only commits. G0 compiler SHA256 f45ad2877cc48a80266f79a7cfeaa4814e33388f3a1a7efbc1ff9869822d0eea is earlier a982701 + research build_evidence producer patch binary, not newly rebuilt stock, not Mac SDK. Reviewed sqrt delta SHA e003c258e52df86a315396197371e355f6ca86413b8ef9d83aaf285ad2685c41; source preimage blob fb5157cacb0a87b0af53dff38a143276ab5f7429; patched blob cc000b5c2ba38f4551c809d075afc348286059c9, SHA 8bcba89101431d6ecd37ec759c45803f68fea34ac6c6d0f9882a5ada936727cc. Driver SHA 62f94fed75c9efa48bc8845150dcf3a506f57cfeb961ec842a428c57f3967baa. Isolated Linux x86-64 G0 commands, separate source roots:

archimedes check selfhost/native/wasm.syl --no-zagd --no-foreground-cache --no-zagd-profile --analyze-strict
archimedes check selfhost/native/znc_target.syl --no-zagd --no-foreground-cache --no-zagd-profile --analyze-strict

23 declared relative-import closure files, 38 edges, exact Git bytes except reviewed wasm patch, closure unchanged after both. Emitter exit1, zero stdout, stderr 27914B SHA e87aa731b73501d4c40bafbd33cfce2841dbde9a014ceec2194c3a726f1203f4. Driver exit1, zero stdout, stderr 615B SHA 5cecebe54b7d0fb75e191185e9ff3420518fa65dea2b7670c5859971810c26ba. Raw receipt SHA 304cb7234eff110bb15d29ea0cf6f3051e3b7626fba0306249e088d2961b01ff. Earlier full strict failure receipt SHA 8f01a4a91e60a48da759dc8a9380da411d2164e6d307c051151e000df2c46549. Both refused, no compilation followed.

## Audit all 61 emitter diagnostics + one driver diagnostic
- 34 L0012: 7 allocated concatenations passed unbound to _zag_eprintln, 8 to wm_err, 19 to a succeeding concat (18 dot-name prefixes and one temporary integer formatting string). Runtime declarations mark concat and integer formatting @alloc; print/write helpers synchronously borrow input by API, not @consumes. Existing native sources use _zag_str_free on owned concat buffers after last synchronous use; do not free literals, AST/token slices or borrowed CLI args. Proposed exact patch names and frees these known temporary allocations. Keep original diagnostic string, error count, print call, allocation/copy ordering apart from release after last use. Direct error-print temps free before _zag_exit; wm_err itself frees its own message buffer but not caller borrowed arg. Dot-name prefix is freed only after concat makes final string; final string deliberately NOT freed by patch.
- 3 L0010 (w_bind_flat_param tag_slot once, fslot twice): real ownership/lifetime ambiguity, retained blocker. wl_add stores original name slice in WSlot (no copy); wl_find and wl_ty read later. Immediate free causes use-after-free. w_end_bindings overwrites slot.name="", losing ownership; w_lower_fn only frees cleanups, then reads slots.ty to emit declaration; no ownership flag distinguishes AST-borrowed vs generated. Require explicit per-slot owned-name bit or per-function owner ledger, dedup identity (not equal bytes), release once when lexical visibility cleared or on function exit. All wl_add calls must classify param names/arm.cap/local names borrowed; generated field/tag slots retained; w_fresh_lit_name result used transitively. No suppression or unknown free.
- 23 A0102: w_lower_expr 14, wl_add 4, wm_register_import 3, wm_register_fn 1, w_emit_float_const 1. Not integer success/failure codes. w_lower_expr returns emitted value type []u8 and records some errors in m.err; branch conditions, structure values, short-circuit can emit wrong stack shape if discarded. Check real Wasm type semantics per path, not fake let/unused status/allow. w_store_struct_lit recomputes w_type_of after emission instead of consuming actual emitted result; separately compare/validate promotion and reuse type after actual type oracle. Branch conditions need truthy/i32 semantics and explicit unsupported result; switch expression fixed i32 slot must reject other result types or produce correct slot. Struct drop must honor void/error and aggregate shape. Registration functions return actual nonnegative indices, not status, and existing on duplicate names; use ordinal/identity checks and validate duplicate type/import kind. wl_add returns slot idx; w_bind_flat_param can derive wasm_idx from it only after proving sole caller starts loc.next and wasm_pi at 0 and never diverges. w_emit_float_const returns canonical f32/f64 tag; w_emit_float_expr currently boolean success and calls with dst. Follow-up consume tag as valid destination proof. These policy/type changes outside narrow lifetime delta.
- 1 A0101 wm_parse_exports inclusive scan deliberately terminal i==names.len short-circuit before names[i]; possible analyzer lacks path proof. Retain blocker. Safe candidate split loop into i<names.len plus one tail token parser, preserving duplicate/empty/trailing-comma and same error order/early exit. No blanket suppression.
- Driver sole L0010 build_gpu mpath: concat(stem_of(path), ".mlir") owned; stem_of borrowed path slice, never free. _zag_write_file synchronous before return, _zag_println synchronous; mpath not returned or retained. Patch frees after error print on failure and after final path print on success. No change file bytes, path, exit. build_wasm out can be borrowed argv or generated allocation, not in actual warnings and not modified.

Totals: proposed lifetime delta addresses 34 explicit unbound temporary allocations plus driver one, without claiming actual analyzer count reduction; 3 retained-name + 23 value/type/index + 1 bound diagnostics remain unresolved. Not expected to pass strict yet. No rerun until remaining independent semantic designs and separate review. No user project/source changed.

## Source-only exact patch
SHA256 0fd51e3774028d0a4ed07ba476707362cf37d26ebcb46dd03715278e7fabbef3, byte length 20626. Expected resulting wasm.syl SHA 6c6ec6a3f630ddb1df4fcd9938d9c3f98456a33c3731b477ab3327d84d28c17d, driver SHA bc2f0c0ebfd41d0d425d98187e5f0948ac5378b7d7b69229225705d6034b777d. Applies ONLY on reviewed V3 sqrt preimage 8bcba89101431d6ecd37ec759c45803f68fea34ac6c6d0f9882a5ada936727cc; not production or complete fix. No source write. Recheck runtime allocation/print/write ABI Linux and Mach-O before use; exact diagnostic text/exits (float range, unknown op, field, unsupported export, duplicate/trailing/empty), no accidental release of WSlot long-lived or borrowed names. Structural lifetime/refusal allocator accounting, valid scalar outputs byte-identical except intended sqrt, exact owner at last use. Then actual strict emitter + driver roots; if either fails preserve logs and stop, no weakened route. Only when both pass, authorized focused driver compile and actual Wasm validator/op159/signed-zero/subnormal/negative/NaN/once-eval parity with native oracle. Full compiler separate.

```diff
--- a/selfhost/native/wasm.syl
+++ b/selfhost/native/wasm.syl
@@ -183,7 +183,9 @@
 }
 
 fn w_float_range_error(s: []u8) void {
-    _zag_eprintln(_zag_str_concat("archimedes: wasm codegen error: floating literal out of range: ", s));
+    let w_diag_text_186: []u8 = _zag_str_concat("archimedes: wasm codegen error: floating literal out of range: ", s);
+    _zag_eprintln(w_diag_text_186);
+    _zag_str_free(w_diag_text_186);
     _zag_exit(1);
 }
 
@@ -684,7 +686,9 @@
 
 fn w_bind_flat_param(loc: *WLocals, env: *ArrayList[WBinding], dl: ArrayList[*Node], pname: []u8, pty: []u8, wasm_idx: *i32) void {
     if (w_is_union_name(dl, pty) == 1) {
-        let tag_slot: []u8 = _zag_str_concat(_zag_str_concat(pname, "."), "tag");
+        let w_owned_prefix_687: []u8 = _zag_str_concat(pname, ".");
+        let tag_slot: []u8 = _zag_str_concat(w_owned_prefix_687, "tag");
+        _zag_str_free(w_owned_prefix_687);
         wl_add(loc, tag_slot, "i32");
         wasm_idx.* = wasm_idx.* + 1;
         let i: i32 = 0;
@@ -695,7 +699,9 @@
                         let j: i32 = 0;
                         while (j < len[Param](u.fields)) {
                             let fp: Param = get[Param](u.fields, j);
-                            let fslot: []u8 = _zag_str_concat(_zag_str_concat(pname, "."), fp.name);
+                            let w_owned_prefix_698: []u8 = _zag_str_concat(pname, ".");
+                            let fslot: []u8 = _zag_str_concat(w_owned_prefix_698, fp.name);
+                            _zag_str_free(w_owned_prefix_698);
                             wl_add(loc, fslot, fp.pty);
                             wasm_idx.* = wasm_idx.* + 1;
                             j = j + 1;
@@ -718,7 +724,9 @@
                         let j: i32 = 0;
                         while (j < len[Param](s.fields)) {
                             let fp: Param = get[Param](s.fields, j);
-                            let fslot: []u8 = _zag_str_concat(_zag_str_concat(pname, "."), fp.name);
+                            let w_owned_prefix_721: []u8 = _zag_str_concat(pname, ".");
+                            let fslot: []u8 = _zag_str_concat(w_owned_prefix_721, fp.name);
+                            _zag_str_free(w_owned_prefix_721);
                             wl_add(loc, fslot, fp.pty);
                             wasm_idx.* = wasm_idx.* + 1;
                             j = j + 1;
@@ -738,7 +746,9 @@
 }
 
 fn w_push_union_flat(buf: *ArrayList[u8], loc: *WLocals, name: []u8, uname: []u8, dl: ArrayList[*Node]) void {
-    let tag_slot: []u8 = _zag_str_concat(_zag_str_concat(name, "."), "tag");
+    let w_owned_prefix_741: []u8 = _zag_str_concat(name, ".");
+    let tag_slot: []u8 = _zag_str_concat(w_owned_prefix_741, "tag");
+    _zag_str_free(w_owned_prefix_741);
     let tidx: i32 = wl_find(loc, tag_slot);
     if (tidx < 0) { wo_i32_const(buf, 0); }
     else { wo_local_get(buf, tidx); }
@@ -750,7 +760,9 @@
                     let j: i32 = 0;
                     while (j < len[Param](u.fields)) {
                         let fp: Param = get[Param](u.fields, j);
-                        let fslot: []u8 = _zag_str_concat(_zag_str_concat(name, "."), fp.name);
+                        let w_owned_prefix_753: []u8 = _zag_str_concat(name, ".");
+                        let fslot: []u8 = _zag_str_concat(w_owned_prefix_753, fp.name);
+                        _zag_str_free(w_owned_prefix_753);
                         let fidx: i32 = wl_find(loc, fslot);
                         if (fidx < 0) { w_zero_const(buf, fp.pty); }
                         else { wo_local_get(buf, fidx); }
@@ -773,7 +785,9 @@
                     let j: i32 = 0;
                     while (j < len[Param](s.fields)) {
                         let fp: Param = get[Param](s.fields, j);
-                        let fslot: []u8 = _zag_str_concat(_zag_str_concat(name, "."), fp.name);
+                        let w_owned_prefix_776: []u8 = _zag_str_concat(name, ".");
+                        let fslot: []u8 = _zag_str_concat(w_owned_prefix_776, fp.name);
+                        _zag_str_free(w_owned_prefix_776);
                         let fidx: i32 = wl_find(loc, fslot);
                         if (fidx < 0) { w_zero_const(buf, fp.pty); }
                         else { wo_local_get(buf, fidx); }
@@ -861,7 +875,9 @@
         while (ti < len[[]u8](arm.tags)) {
             let tv: i32 = w_arm_tag_value(m.*.decls, kind, uname, get[[]u8](arm.tags, ti));
             if (kind == 2) {
-                let tag_slot: []u8 = _zag_str_concat(_zag_str_concat(subj_name, "."), "tag");
+                let w_owned_prefix_864: []u8 = _zag_str_concat(subj_name, ".");
+                let tag_slot: []u8 = _zag_str_concat(w_owned_prefix_864, "tag");
+                _zag_str_free(w_owned_prefix_864);
                 let tidx: i32 = wl_find(loc, tag_slot);
                 if (tidx < 0) { wm_err(m, "switch on unknown union"); wo_i32_const(buf, 0); }
                 else { wo_local_get(buf, tidx); }
@@ -882,7 +898,9 @@
                 let vtag: []u8 = get[[]u8](arm.tags, 0);
                 let payty: []u8 = w_union_field_type(m.*.decls, uname, vtag);
                 if (payty.len == 0) { payty = "i32"; }
-                let src_slot: []u8 = _zag_str_concat(_zag_str_concat(subj_name, "."), vtag);
+                let w_owned_prefix_885: []u8 = _zag_str_concat(subj_name, ".");
+                let src_slot: []u8 = _zag_str_concat(w_owned_prefix_885, vtag);
+                _zag_str_free(w_owned_prefix_885);
                 let sidx2: i32 = wl_find(loc, src_slot);
                 if (sidx2 < 0) { wm_err(m, "union capture source missing"); }
                 else {
@@ -918,7 +936,9 @@
         let fin: FieldInit = get[FieldInit](s.fields, 0);
         let vidx: i32 = w_union_variant_index(dl, s.sname, fin.name);
         if (vidx < 0) { vidx = 0; }
-        let tag_slot: []u8 = _zag_str_concat(_zag_str_concat(lname, "."), "tag");
+        let w_owned_prefix_921: []u8 = _zag_str_concat(lname, ".");
+        let tag_slot: []u8 = _zag_str_concat(w_owned_prefix_921, "tag");
+        _zag_str_free(w_owned_prefix_921);
         let tidx: i32 = wl_find(loc, tag_slot);
         wo_i32_const(buf, vidx);
         wo_local_set(buf, tidx);
@@ -927,7 +947,9 @@
         let et: []u8 = w_lower_expr(buf, fin.val, env, loc, m);
         if (is_i64_ty(fty) == 1 && is_i64_ty(et) == 0) { wo_i32_to_i64(buf); }
         if (is_i64_ty(fty) == 0 && is_i64_ty(et) == 1) { wb_push(buf, 167); }
-        let vslot: []u8 = _zag_str_concat(_zag_str_concat(lname, "."), fin.name);
+        let w_owned_prefix_930: []u8 = _zag_str_concat(lname, ".");
+        let vslot: []u8 = _zag_str_concat(w_owned_prefix_930, fin.name);
+        _zag_str_free(w_owned_prefix_930);
         let vidx2: i32 = wl_find(loc, vslot);
         wo_local_set(buf, vidx2);
     }
@@ -954,7 +976,9 @@
             if (is_f64_ty(et3) == 1) { wo_f64_to_f32(buf); }
             else if (is_f32_ty(et3) == 0 && is_int_ty(et3) == 1) { wo_i32_to_f64(buf); wo_f64_to_f32(buf); }
         }
-        let slot: []u8 = _zag_str_concat(_zag_str_concat(lname, "."), fin.name);
+        let w_owned_prefix_957: []u8 = _zag_str_concat(lname, ".");
+        let slot: []u8 = _zag_str_concat(w_owned_prefix_957, fin.name);
+        _zag_str_free(w_owned_prefix_957);
         let idx: i32 = wl_add(loc, slot, fty);
         wo_local_set(buf, idx);
         fi = fi + 1;
@@ -975,7 +999,9 @@
                         while (k < s.fields.len && @strEq(get[FieldInit](s.fields, k).name, p.name) == 0) { k = k + 1; }
                         if (k == s.fields.len && (wm_scalar_type(p.pty) == 1 || is_i64_ty(p.pty) == 1 ||
                             is_f32_ty(p.pty) == 1 || @strEq(p.pty, "u32"))) {
-                            let path: []u8 = _zag_str_concat(_zag_str_concat(lname, "."), p.name);
+                            let w_owned_prefix_978: []u8 = _zag_str_concat(lname, ".");
+                            let path: []u8 = _zag_str_concat(w_owned_prefix_978, p.name);
+                            _zag_str_free(w_owned_prefix_978);
                             let slot_id: i32 = wl_add(loc, path, p.pty);
                             w_zero_const(buf, p.pty);
                             wo_local_set(buf, slot_id);
@@ -1028,7 +1054,9 @@
 }
 
 fn w_init_union_slots(buf: *ArrayList[u8], loc: *WLocals, dl: ArrayList[*Node], lname: []u8, uname: []u8) void {
-    let tag_slot: []u8 = _zag_str_concat(_zag_str_concat(lname, "."), "tag");
+    let w_owned_prefix_1031: []u8 = _zag_str_concat(lname, ".");
+    let tag_slot: []u8 = _zag_str_concat(w_owned_prefix_1031, "tag");
+    _zag_str_free(w_owned_prefix_1031);
     wo_i32_const(buf, 0);
     let tidx: i32 = wl_add(loc, tag_slot, "i32");
     wo_local_set(buf, tidx);
@@ -1040,7 +1068,9 @@
                     let j: i32 = 0;
                     while (j < len[Param](u.fields)) {
                         let fp: Param = get[Param](u.fields, j);
-                        let fslot: []u8 = _zag_str_concat(_zag_str_concat(lname, "."), fp.name);
+                        let w_owned_prefix_1043: []u8 = _zag_str_concat(lname, ".");
+                        let fslot: []u8 = _zag_str_concat(w_owned_prefix_1043, fp.name);
+                        _zag_str_free(w_owned_prefix_1043);
                         w_zero_const(buf, fp.pty);
                         let fidx: i32 = wl_add(loc, fslot, fp.pty);
                         wo_local_set(buf, fidx);
@@ -1290,7 +1320,9 @@
             if (c >= 'a' && c <= 'f') { d = (c as i64) - 87; }
             else if (c >= 'A' && c <= 'F') { d = (c as i64) - 55; }
             if (d < 0 || d >= base) {
-                _zag_eprintln(_zag_str_concat("archimedes: wasm codegen error: unsupported integer literal: ", s));
+                let w_diag_text_1293: []u8 = _zag_str_concat("archimedes: wasm codegen error: unsupported integer literal: ", s);
+                _zag_eprintln(w_diag_text_1293);
+                _zag_str_free(w_diag_text_1293);
                 _zag_exit(1);
             }
             acc = acc * base + d;
@@ -1315,7 +1347,10 @@
 fn w_fresh_lit_name(loc: *WLocals) []u8 {
     let n: i32 = loc.*.lit_n;
     loc.*.lit_n = loc.*.lit_n + 1;
-    return _zag_str_concat("__lit", _zag_i64_to_str(n as i64));
+    let number: []u8 = _zag_i64_to_str(n as i64);
+    let result: []u8 = _zag_str_concat("__lit", number);
+    _zag_str_free(number);
+    return result;
 }
 
 fn wl_find(loc: *WLocals, name: []u8) i32 {
@@ -1361,7 +1396,9 @@
 }
 
 fn wm_err(m: *WMod, msg: []u8) void {
-    _zag_eprintln(_zag_str_concat("archimedes: wasm codegen error: ", msg));
+    let w_diag_text_1364: []u8 = _zag_str_concat("archimedes: wasm codegen error: ", msg);
+    _zag_eprintln(w_diag_text_1364);
+    _zag_str_free(w_diag_text_1364);
     m.*.err = m.*.err + 1;
 }
 
@@ -1505,7 +1542,9 @@
     if (@strEq(op, "^")) { wb_push(buf, 115); return; }
     if (@strEq(op, "<<")) { wb_push(buf, 116); return; }
     if (@strEq(op, ">>")) { wb_push(buf, 117); return; }
-    _zag_eprintln(_zag_str_concat("archimedes: wasm codegen error: unsupported binary operator ", op));
+    let w_diag_text_1508: []u8 = _zag_str_concat("archimedes: wasm codegen error: unsupported binary operator ", op);
+    _zag_eprintln(w_diag_text_1508);
+    _zag_str_free(w_diag_text_1508);
     _zag_exit(1);
 }
 
@@ -1526,7 +1565,9 @@
     if (@strEq(op, "^")) { wb_push(buf, 133); return; }
     if (@strEq(op, "<<")) { wb_push(buf, 134); return; }
     if (@strEq(op, ">>")) { wb_push(buf, 135); return; }
-    _zag_eprintln(_zag_str_concat("archimedes: wasm codegen error: unsupported binary operator ", op));
+    let w_diag_text_1529: []u8 = _zag_str_concat("archimedes: wasm codegen error: unsupported binary operator ", op);
+    _zag_eprintln(w_diag_text_1529);
+    _zag_str_free(w_diag_text_1529);
     _zag_exit(1);
 }
 
@@ -1541,7 +1582,9 @@
     if (@strEq(op, ">"))  { wb_push(buf, 94); return; }
     if (@strEq(op, "<=")) { wb_push(buf, 95); return; }
     if (@strEq(op, ">=")) { wb_push(buf, 96); return; }
-    _zag_eprintln(_zag_str_concat("archimedes: wasm codegen error: unsupported binary operator ", op));
+    let w_diag_text_1544: []u8 = _zag_str_concat("archimedes: wasm codegen error: unsupported binary operator ", op);
+    _zag_eprintln(w_diag_text_1544);
+    _zag_str_free(w_diag_text_1544);
     _zag_exit(1);
 }
 
@@ -1556,7 +1599,9 @@
     if (@strEq(op, ">"))  { wb_push(buf, 100); return; }
     if (@strEq(op, "<=")) { wb_push(buf, 101); return; }
     if (@strEq(op, ">=")) { wb_push(buf, 102); return; }
-    _zag_eprintln(_zag_str_concat("archimedes: wasm codegen error: unsupported binary operator ", op));
+    let w_diag_text_1559: []u8 = _zag_str_concat("archimedes: wasm codegen error: unsupported binary operator ", op);
+    _zag_eprintln(w_diag_text_1559);
+    _zag_str_free(w_diag_text_1559);
     _zag_exit(1);
 }
 
@@ -1756,7 +1801,9 @@
                 return "";
             }
             if (@strEq(u.op, "-") == 0 && @strEq(u.op, "!") == 0) {
-                wm_err(m, _zag_str_concat("unsupported unary operator ", u.op));
+                let w_diag_text_1759: []u8 = _zag_str_concat("unsupported unary operator ", u.op);
+                wm_err(m, w_diag_text_1759);
+                _zag_str_free(w_diag_text_1759);
             }
             let et: []u8 = w_lower_expr(buf, u.e, env, loc, m);
             if (is_f64_ty(et) == 1) { wo_un_f64(buf, u.op); return "f64"; }
@@ -1853,7 +1900,9 @@
                         wo_i32_const(buf, eidx);
                         return x.name;
                     }
-                    let fname: []u8 = _zag_str_concat(_zag_str_concat(x.name, "."), f.fname);
+                    let w_owned_prefix_1856: []u8 = _zag_str_concat(x.name, ".");
+                    let fname: []u8 = _zag_str_concat(w_owned_prefix_1856, f.fname);
+                    _zag_str_free(w_owned_prefix_1856);
                     let idx: i32 = wl_find(loc, fname);
                     if (idx >= 0) {
                         wo_local_get(buf, idx);
@@ -1862,7 +1911,9 @@
                 }
                 else => { }
             }
-            wm_err(m, _zag_str_concat("unsupported or unknown field .", f.fname));
+            let w_diag_text_1865: []u8 = _zag_str_concat("unsupported or unknown field .", f.fname);
+            wm_err(m, w_diag_text_1865);
+            _zag_str_free(w_diag_text_1865);
             return "i32";
         }
         .switch_ => |sw| {
@@ -1886,7 +1937,9 @@
                 while (ti < len[[]u8](arm.tags)) {
                     let tv: i32 = w_arm_tag_value(m.*.decls, kind, uname, get[[]u8](arm.tags, ti));
                     if (kind == 2) {
-                        let tag_slot: []u8 = _zag_str_concat(_zag_str_concat(subj_name, "."), "tag");
+                        let w_owned_prefix_1889: []u8 = _zag_str_concat(subj_name, ".");
+                        let tag_slot: []u8 = _zag_str_concat(w_owned_prefix_1889, "tag");
+                        _zag_str_free(w_owned_prefix_1889);
                         let tidx: i32 = wl_find(loc, tag_slot);
                         if (tidx < 0) { wo_i32_const(buf, 0); }
                         else { wo_local_get(buf, tidx); }
@@ -1905,7 +1958,9 @@
                         let vtag: []u8 = get[[]u8](arm.tags, 0);
                         let payty: []u8 = w_union_field_type(m.*.decls, uname, vtag);
                         if (payty.len == 0) { payty = "i32"; }
-                        let src_slot: []u8 = _zag_str_concat(_zag_str_concat(subj_name, "."), vtag);
+                        let w_owned_prefix_1908: []u8 = _zag_str_concat(subj_name, ".");
+                        let src_slot: []u8 = _zag_str_concat(w_owned_prefix_1908, vtag);
+                        _zag_str_free(w_owned_prefix_1908);
                         let sidx2: i32 = wl_find(loc, src_slot);
                         if (sidx2 >= 0) {
                             let cidx: i32 = wl_add(loc, arm.cap, payty);
@@ -2034,7 +2089,9 @@
             if (ty.len == 0) { ty = "i32"; }
             if (m.*.exports.len > 0 && wm_scalar_type(ty) == 0 && @strEq(ty, "*f64") == 0 &&
                 @strEq(ty, "[]u8") == 0 && w_is_struct_name(m.*.decls, ty) == 0) {
-                wm_err(m, _zag_str_concat("unsupported Wasm local type: ", ty));
+                let w_diag_text_2037: []u8 = _zag_str_concat("unsupported Wasm local type: ", ty);
+                wm_err(m, w_diag_text_2037);
+                _zag_str_free(w_diag_text_2037);
             }
             switch (l.expr.*) {
                 .slit => |lit| {
@@ -2057,7 +2114,9 @@
                             let fin: FieldInit = get[FieldInit](s.fields, fi);
                             let fty: []u8 = w_struct_field_type(m.*.decls, s.sname, fin.name);
                             if (fty.len == 0) { fty = "i32"; }
-                            let slot: []u8 = _zag_str_concat(_zag_str_concat(l.name, "."), fin.name);
+                            let w_owned_prefix_2060: []u8 = _zag_str_concat(l.name, ".");
+                            let slot: []u8 = _zag_str_concat(w_owned_prefix_2060, fin.name);
+                            _zag_str_free(w_owned_prefix_2060);
                             push[WBinding](env, WBinding{ .name = slot, .ty = fty });
                             fi = fi + 1;
                         }
@@ -2241,7 +2300,9 @@
             .fn_decl => |f| {
                 if (f.is_extern == 0 && len[[]u8](f.tparams) == 0) {
                     if (f.ret.len > 0 && f.ret[0] == '!') {
-                        wm_err(m, _zag_str_concat("Wasm error-union results and cleanup are unsupported in ", f.name));
+                        let w_diag_text_2244: []u8 = _zag_str_concat("Wasm error-union results and cleanup are unsupported in ", f.name);
+                        wm_err(m, w_diag_text_2244);
+                        _zag_str_free(w_diag_text_2244);
                         return;
                     }
                     if (m.*.exports.len > 0) { wm_check_signature(m, f); }
@@ -2292,14 +2353,18 @@
 
 fn wm_check_signature(m: *WMod, f: FnDecl) void {
     if (wm_scalar_type(f.ret) == 0 && @strEq(f.ret, "void") == 0) {
-        wm_err(m, _zag_str_concat("unsupported Wasm library result type: ", f.ret));
+        let w_diag_text_2295: []u8 = _zag_str_concat("unsupported Wasm library result type: ", f.ret);
+        wm_err(m, w_diag_text_2295);
+        _zag_str_free(w_diag_text_2295);
     }
     let i: i32 = 0;
     while (i < f.params.len) {
         let ty: []u8 = get[Param](f.params, i).pty;
         if (@strEq(ty, "*f64")) { m.*.has_memory = 1; }
         else if (wm_scalar_type(ty) == 0) {
-            wm_err(m, _zag_str_concat("unsupported Wasm library parameter type: ", ty));
+            let w_diag_text_2302: []u8 = _zag_str_concat("unsupported Wasm library parameter type: ", ty);
+            wm_err(m, w_diag_text_2302);
+            _zag_str_free(w_diag_text_2302);
         }
         i = i + 1;
     }
@@ -2316,7 +2381,9 @@
             let j: i32 = 0;
             while (j < m.*.exports.len) {
                 if (@strEq(get[[]u8](m.*.exports, j), name)) {
-                    wm_err(m, _zag_str_concat("duplicate Wasm export: ", name));
+                    let w_diag_text_2319: []u8 = _zag_str_concat("duplicate Wasm export: ", name);
+                    wm_err(m, w_diag_text_2319);
+                    _zag_str_free(w_diag_text_2319);
                     return;
                 }
                 j = j + 1;
@@ -2335,7 +2402,9 @@
                 k = k + 1;
             }
             if (found != 1) {
-                wm_err(m, _zag_str_concat("expected one defined public function for Wasm export: ", name));
+                let w_diag_text_2338: []u8 = _zag_str_concat("expected one defined public function for Wasm export: ", name);
+                wm_err(m, w_diag_text_2338);
+                _zag_str_free(w_diag_text_2338);
                 return;
             }
             push[[]u8](&m.*.exports, name);
--- a/selfhost/native/znc_target.syl
+++ b/selfhost/native/znc_target.syl
@@ -215,12 +215,14 @@
     let mpath: []u8 = _zag_str_concat(stem_of(path), ".mlir");
     if (_zag_write_file(mpath, mbuf.data[0..mbuf.len]) != 0) {
         _zag_println("znc-target: failed to write MLIR");
+        _zag_str_free(mpath);
         return 1;
     }
     _zag_print("archimedes: [gpu-");
     _zag_print(target);
     _zag_print("] wrote MLIR ");
     _zag_println(mpath);
+    _zag_str_free(mpath);
     return 0;
 }
 
```


---

# Independent Archimedes strict cleanup source review

Verdict: ACCEPT as a research-only source checkpoint. No strict/build/native/Wasm promotion.

I read the exact proposal and pinned public Sylorlabs/Sylor tree at 2110a4db86f40283288413acac94d72b6c060674. Independently recomputed SHA256 with a hosted pure-JS implementation (known abc digest control passed): exact diff 20,626 bytes, 0fd51e3774028d0a4ed07ba476707362cf37d26ebcb46dd03715278e7fabbef3. 34 hunks, all 34 old-side contexts uniquely matched the actual pinned stock wasm / driver files (some shifted +145/+158 lines by the sqrt patch; no changed source overlap). This is independent stock-context confirmation, not independent reconstruction of the prior V3 patched source; parent already separately applied the exact patch in memory to that preimage.

Allocation count: 7 immediate eprintln concat buffers, 8 caller-owned wm_err message concat buffers, 18 dot-name prefix allocations, 1 temporary i64 formatting buffer = 34 Wasm releases. Driver has two mutually exclusive release statements for one mpath allocation (failure or success); 36 textual free sites total. No added free targets a final fslot/tag_slot/path/name, AST/literal, borrowed parameter/CLI slice, or duplicated ownership alias. No effect/status/lint weakening or operation rewrite.

Runtime source:
- std/rt.syl 73e930e8fc6420d20c72b124ca15a969e9281c5a lines 27-36 marks concat/i64_to_str @alloc and print variants @io; write_file line45 synchronous API. Existing parse.syl 1a58c7cf1c6c0b9221453503eb5b62582a14f884 lines 3004, 3009, 3016, 3023, 3029, 3151, 3155 already uses _zag_str_free, and analyzer 1) class-4 acquisition/release on lines 85-104, 2) L0012 docs/logic 807-845 explicitly says bind and free intermediates. No new runtime contract.
- Native x86 ncodegen.syl blob a176bb7e925302a13c2841138d3615a11028f22e: _zag_str_free loads only data pointer and calls free 5174-5187; result descriptor copied separately 5192-5201; concat malloc(a.len+b.len) then copies both input bytes before returning independent result 10151-10184, i64 format malloc/copy/return 10285-10310. Synchronous stderr write 10120-10148 (callsite 5528-5545), stdout write+return 8395-8401. write_file 10457 onward copies path to private C-string, opens and frees only that copy then synchronously writes and closes. No input ownership transfer.
- Native ARM64 acodegen.syl blob db54a49e5e47ffb817eb849e9faf27d185fb0a3f: free only data pointer at 5232-5244; descriptor result copied and descriptor reclaimed separately 4767-4776; concat allocates and copies both bytes before return 9635-9670; int-format own 32-byte allocation 9371-9396, copies digits into destination 9439-9462. Direct synchronous stderr 5447-5462 and stdout 8216-8221. write_file 9814 onward copies path, calls openat then frees copied path and synchronously writes/close. Same source handles target macOS flags at 9822-9824; allocator release notes Darwin syscall register x16 at 8587-8613. This is source ABI evidence, not Mac runtime execution or allocator performance.
- wasm.syl fb5157cacb0a87b0af53dff38a143276ab5f7429 stock 1176-1198: wl_add retains original slice and wl_find/wl_ty read later. w_end_bindings 1860-1869 overwrites slot.name, retains types/indices. Final allocated names must not be blindly freed while alive or once ownership is lost. wm_err stock 1218-1221 only concatenates borrowed msg, prints and increments error; proposed owned temporary frees after synchronous print, callers only free their own temporary message afterward. znc_target.syl 1515252f3b79010540dddef43fe2b70f818a25b5 stem_of 159-175 returns borrowed slice, and build_gpu 210-224 uses independent concat mpath only through write_file and final print; release each terminal branch exactly once.

The proposal retains all 27 other emitter diagnostics: 3 actual WSlot ownership ambiguity, 23 discarded type/index/value returns, 1 bounds proof. No guarantee strict analyzer will reduce count by 34; re-run actual focused strict emitter + driver roots only when independently reviewed remaining semantic designs are ready, preserve any refusal without weakening. Full strict source failure is separate; no stock strict-pass claim. Add native ownership/last-use and malformed-error text/status controls before promotion. No source writes, compilation, native execution, Mac/cloud attachment, or push in this review.
