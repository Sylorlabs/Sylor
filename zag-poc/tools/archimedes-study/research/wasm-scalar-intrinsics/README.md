# Wasm f64.sqrt proposal V3 (research only; uncompiled)

Pinned source exactly d0fcbcb4ed0713b0bbd790f025f2399d26b36216 on codex/sylor-2027, selfhost/native/wasm.syl Git blob fb5157cacb0a87b0af53dff38a143276ab5f7429 (same blob at 1336bc2). V1 source held; V2 independent source accept only for isolated validation with two residual guards. V3 adds both without changing the remaining reviewed V2 fragments. The exact frozen website SDK compiler binary (SHA256 3e9ff8b406266a4508aea4c117431cc23477d24963e800596c0b8b02127f4561) has unestablished source provenance; no attempt to modify or replace it. No actual compile/native/Wasm run/default or active compiler changes.

Evidence from current pinned source:
https://github.com/Sylorlabs/Sylor/blob/d0fcbcb4ed0713b0bbd790f025f2399d26b36216/zag-poc/selfhost/native/wasm.syl
https://github.com/Sylorlabs/Sylor/blob/d0fcbcb4ed0713b0bbd790f025f2399d26b36216/zag-poc/selfhost/ast.syl
Wasm w_flatten_pty (line 584 onward) checks union and struct names before the scalar fallback. Thus a synthetic or parser-admitted aggregate named f64 could defeat type-spelling proof. V3 w_sqrt_scalar_f64_available uses actual w_is_struct_name, w_is_union_name and conservatively w_is_enum_name. It must pass for direct intrinsic admission and root proof helper. FnDecl.caps is documented as capture count (>0 for hoisted capturing closures); reject any nonzero caps in matching ordinary-call witness. Other V2 exact controls retained: true/false reserved ID checks before environment, local_signature markers, reserved print/_/@ and native reserved spellings, no local/global/type/function shadow of direct unqualified sqrt, unique ordinary function exact f64 arguments/result with no casts/integer or f32 promotions, actual WLocals slot type cross-check. This is deliberately narrow backend-local f64 admission, not a broader typed provenance or exact-decimal claim. Existing declared user sqrt uses legacy ordinary Wasm call route, not hijacked; native x86 legacy already reserves spelling, so no cross-backend parity assertion for that collision.

## Exact source-only patch fragments against pinned unmodified blob

All three anchors matched once in actual fetched source. The accompanying unified patch was constructed and replayed in memory against the pinned blob, reproducing the exact three reviewed insertion fragments. It is an inert research artifact; it is not applied by this commit. V3 is a source draft only; parser/analyzer/build acceptance remains unverified. Do not apply V1/V2 or edit live source.

1. Before `fn w_type_of(n: *Node, env: ArrayList[WBinding], dl: ArrayList[*Node]) []u8 {` insert:
[Exact reviewed fragment is present in `wasm-f64-sqrt-research.patch`.]

2. In w_type_of .call before `if (@strEq(cn, "print_i32"))  { return "void"; }` insert:
[Exact reviewed fragment is present in `wasm-f64-sqrt-research.patch`.]

3. In w_lower_expr .call before `if (@strEq(cn, "__catch") || @strEq(cn, "__catchc")) {` insert:
[Exact reviewed fragment is present in `wasm-f64-sqrt-research.patch`.]

## Required synthetic negatives added in V3
- Create test declaration set containing synthetic StructDecl named f64 with two i32 fields (scalar-looking spelling but actual flattened count two). Existing w_flatten_pty confirms actual flattening; w_sqrt_call_shape/admitted and root w_sqrt_operand_f64 must return 0 even if WBinding and WLocals both say f64, no opcode admitted. Repeat UnionDecl named f64 with tag+payload and EnumDecl named f64. If actual parser prohibits these spellings, retain parser-refusal negative and explicit AST-helper malformed-declaration controls; never relax parser to run a negative. Unrelated normal struct/union/enum names must not make valid cases fail.
- Direct synthetic FnDecl with name fixture_f64, ret f64, exact one declared f64 parameter, caps=1 with capture metadata and declared matching actual argument; ordinary-call witness must refuse despite passing signature-shaped conditions. Same fixture caps=0, nongeneric, nonextern, ordinary no shadow should pass the narrow admission; then full actual Wasm validator tests genuine legal function call and native x86 oracle. Cover caps<0 malformed AST as refusal too. Parser-prohibited closure states checked by direct helper only, not production runtime or modifying call resolution. 
- Retain V2 direct AST helper controls for true/false marked f64 inside expressions, reserved print and catch declarations, mixed f32, mismatched WLocals, namespace collisions, local_signature, duplicate or ambiguous call, arity and generic args, ordinary declared sqrt not hijacked, all no output for invalid genuine intrinsic. Full actual named-export positive fixture should inspect parsed Wasm body op0x9f and imports, compare native SQRTSD oracle signed-zero, subnormal, finite extrema, negative/NaN classification, +Inf and actual SDK real shade normalization/film. No NaN payload bit claim or GLSL highp precision identity. Report actual parser/refusal separately from helper behavior, source acceptance separately from execution. Prior V2 full oracle plan and original artifact provenance remain at the prior research review.

No native execution, no compiler/default/publisher changes, no frozen SDK patch, no active user computer access.
## Independent source verification

Independent reviewers checked the actual pinned source and exact AST/namespace fields, corrected reserved-name, physical local slot, type-name shadow and captured-closure controls, and accepted V3 only for a future isolated compiler/validator experiment. An independent checkpoint replay verified the patch applies to the pinned text and makes exactly three insertions. No active compiler file has been changed. Actual strict compilation, Wasm validation, value comparisons and real SDK shade lowering are all unrun; this does not repair the frozen website compiler until its build provenance and compatible integration are verified.
