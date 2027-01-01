# Combined admission + proof-native V2 exact source seal — actual experimental stage1

The native validation subsequently completed; native-gates/STATUS.md and relative receipts distinguish actual evidence from this preserved prebuild design. Candidate SHA256 2e10cc4e78aa07903a233b4375eb13eb43e6f31306dbf9c5883b04d5fe333b18. The V1 stale source mutation failure is now an actual V2 refusal; mutable literal bytes, alias cleanup, proof sealing, exact limits, 7th/8th stack ABI and nested direct/indirect function values passed. The 65-distinct-function fixture admits exactly 64 plans, then uses safe fallback; this is not a measured RSS bound. All 48 admission replays passed, including 32 refusal records. No timing claim, compiler fixedpoint, production/default or alternate backend claim.

The exact final patch stack and source fingerprint are retained. Earlier draft/reviewed deltas are omitted to avoid confusing source-only versions with the verified final candidate. Fixtures, independent model and recorded native gate results are present; binaries, semantic caches and private paths are not. For reproducibility build in an isolated base checkout using the exact patch stack and STATUS command/seed, then use proof-fixtures/run.sh and additional-fixtures/run.sh with scratch output and verified compilers; focused sources expect patched zag-poc-root imports. The prior runtime fixture and runtime-oracle.py reproduce its 223 cases. The admission replay script takes the prior gate evidence as input, including an intentionally preseeded ordinary semantic record, which is not committed; native-gates/admission contains exact tested source/manifests and result receipts for the observed replay. The historical original-artifact-SHA256SUMS includes intentionally omitted binary/cache artifacts and original logs. Copied receipt paths are sanitized and log trailing whitespace normalized; patch bytes preserved exactly. Initial missing /usr/bin/time wrapper error occurred before compiler launch, retained separately from the one actual bounded stage1 build.

Apply immutable 768af7d runtime.patch first (dependency-runtime.patch), then
exact combined-parent-delta.patch (previous independent admission+proof merge
SHA25c7aa...8c61), then source-seal-v2-final-delta.patch. The combined parent
manifest hash b3eaf3...eb97 and aggregate fingerprint 692775...4c32 verified.
Final exact source hashes are in final-source-receipt.json; original V1 native
archive and combined-parent files remain unchanged. Only two compiler source
files change in final V2 delta; native leaf, encoder, optimizer and central
admission policy retain exact parent code.

Why: actual V1 native evidence (archive SHA94969d...2659) passed normal
native outputs and ABI witness, but independent actual focused witness mutated
the retained detached source expression a/3 -> a/7 in place while fallback
unchanged; source plan still admitted. Existing native-vs-fallback shape check
is valid, not enough source-to-proof identity validation.

V2 captures exact owned semantic AST transcript and exact proof value directly
after successful existing source arithmetic admission, before fallback
generation. Every ordered source node has an exact borrowed pointer identity;
supported FnDecl name, origin, line, effect/capture metadata, public/external
flags, annotations, parameter names/types/effects/contracts/alignments, body
count, let/return flags, exact literal/identifier/operator strings (with
length-prefix copied byte contents), operand order, and normalized proof
bias/denominator/coefficients/validity are bound. Unknown shapes, compact range,
unproved flags, budgets refuse new leaf. Full source AST match at native
consumption streams against owned byte/node arrays without allocation or
re-running source algebra. No collision-prone hash or borrowed text comparison.
Existing generated fallback structural matcher and unique symbol, one-use
sidecar and ABI restrictions remain. This proves semantic AST identity;
external NodeOrigin table, source file raw whitespace/comment spelling not
in AST is not part of this affine proof. Upstream admission owns source
artifact authority. Actual detached-source mutation invalidates this native
sidecar; prior ordinary AST fallback remains the exact previous lowering.
No new promise that unrelated compiler passes may mutate retired source.

Memory: capture at most 65536 transcript bytes, 4096 borrowed node references
and depth128 per function. At most 64 plans per lowering invocation, later
valid marked functions use ordinary AST fallback before capture. Logical
retained backing bound <=4MiB bytes +262144 node refs (2MiB on 64-bit host),
plus 64 plan/seal objects, not total compiler RSS or allocator overhead.
Only marked admitted source attempts allocation. Partial capture release on
budget failure. Both normal and missing-main exits call xrl_native_release_plans;
it erases duplicate pointer aliases before one sole release, then frees list
and resets data/len/cap, so repeated cleanup safe. Source/parameter/AST pointers
are borrowed and untouched. No normal-program sidecar allocations.

Independent model: exact transcript/identity concept, 32 mutation/refusal/
cleanup falsifications and explicit boundary checks; see seal-model-receipt.json.
NOT actual V2 native compiler execution. Focused source_seal_identity includes
actual V1 same-pointer mutation challenge, same-content clone, in-place mutable
token backing change, source flags/name/param/origin/order, forged proof plus
matching fallback, exact byte/node/depth limits, partial capture refusal,
program 64 cap and aliased/repeated cleanup. The V1 focused tests use the
new release_plans helper to avoid leaking new seals. Actual encoder and
corrected poisoned ABI fixture carried forward unchanged. New ordinary
nested-direct and nested-indirect fixtures: 346 rows*3 outputs against
independent Fraction, live evaluator stack with 7/8 arguments, all extrema,
distinct seventh/eighth coefficients, first nonzero -1 after zero terms,
callee function value branch if baseline/candidate supports it. Refuse
unsupported indirect syntax honestly; do not weaken checker.

Before any promotion, one approved combined native stage1 build and
all separate admission-fixture gates (including cache/daemon/unsupported
targets), native prior constant/runtime 223 rows and broader 257-row affine
suite, direct/nested/callback cases, focused source seal/encoder/ABI tests,
old 2026 and unmarked byte identities; preserve exact evidence and separate
full stage2/3 fixedpoint later. No timings or native V2 build performed here.
