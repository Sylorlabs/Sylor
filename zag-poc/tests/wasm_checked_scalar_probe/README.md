# Research checkpoint: checked scalar ZIR to browser-target Wasm

Pinned to Sylor main `b287e04fe118595f577f877fae29f70bb87a8133`.
This is a standalone focused proof of a possible typed backend seam, **not**
a production optimizer, default pipeline, browser UI run, or CLI change.
The checked-in Wasm, AST, native and ZIR sources are not patched.
The previous signed opcode correction is independent; the new route does
not call the normal AST Wasm expression emitter and is not its fallback.

## What changes

The ordinary emitter can disagree with itself about the signedness of
`(a+b)<b`: static expression inspection follows an operand, while
actual Wasm-wide arithmetic reports `u64`. The proposed seam takes types
once from the exact source snapshot and its verified raw ZIR. It parses
through the real Sylor frontend, calls the existing shared typed
expression/effect checks, then uses
`zir_prepare_production_with_origins`. That producer's raw authority is
necessary, **not sufficient**: zero coverage errors and use-before-def
checks alone do not establish supported semantics or types for this
backend.

The independent checker matches exactly one root-owned, ordinary function
`main`, one return, and a bounded tree of declared parameter IDs and
binary expressions to the actual raw ZIR's postorder. It checks original
unique source-node records and exact root origin fields and ranges;
actual SSA definitions, operands and metadata are compared to those
matched in scope. It checks raw authority/no transform, type and shape
at every step, effects/regions, exact predicate attributes, final return
identity and exhausted operations. No source text is parsed again and
no ordinary Wasm AST type guessing is used: opcode choice consumes only
a normalized checked plan from those exact ZIR operands. The final
module reuses the production Wasm function/module assembler and scalar
local/return bytecode helpers.

Admitted types: homogeneous, explicitly signed i32 or i64 parameters;
i32/i64 arithmetic and same-type relations; canonical bool predicate
results and equality/inequality composition over those results. Wasm bool
results are physical i32. Arbitrary incoming bool values are deliberately
excluded instead of silently imposing a host normalization ABI. No
literals, casts, locals, imports, globals, indirect/direct calls,
memory, branch/block syntax, unsigned or mixed numeric widths, effects,
or v2-only surface is admitted. Failure in this prototype produces no
Wasm artifact, not an implicit legacy route.

## Evidence

The focused emitter built once in 106.128 seconds using the pinned x86
seed. This is build provenance, not a compiler speed measurement.
Eighteen independent positive fixtures execute in Node V8 and through
strict native x86 mirrors: **2,658 full dynamic cases per backend**.
All six predicates are covered at both widths. i64 inputs reach V8 as
exact BigInts and are echoed by the native oracle to check actual parsed
width. The wrap witness `(a+b)<b` passes 169/169 (ordinary strict stock
Wasm gives 156 wrong), including 36 real overflow cases. `MAX + 1 < 1`
is true and `MIN + (-1) < -1` is false *after* two's-complement wrapping;
a shortcut to the sign of `a` fails on those edges. An independent small
binary decoder verifies that exact module has type/function/export/code
only, 0 imports, and actual `i64.add` followed by `i64.lt_s`, with typed
local slots and sole `main` export. The arithmetic and comparison
opcodes are those of the
[WebAssembly Core Specification](https://www.w3.org/TR/2026/CRD-wasm-core-2-20261012/#binary-instr).

Twenty out-of-scope sources, including a source `!` that raw lowering can
erase, are refused without output. Nine targeted test-only changes to
actual produced authority/IR are also refused, including an otherwise
well-shaped swap of valid operands and a correct-looking but wrong
comparison predicate. Source origin, operand type, return SSA identity,
undefined/duplicate SSA, coverage and transformation are covered.
An existing-output sentinel is unchanged. The corruption switch is in
this experimental test harness only and is not a production input format.

## Reproduce

Use the clean pin's `zag-poc` as `PIN` and a new external scratch location:
```sh
python3 build.py "$PIN" "$NEW_SCRATCH" --cpu 2
python3 fixtures.py "$NEW_SCRATCH/fixtures"
python3 check.py "$PIN" "$NEW_SCRATCH" "$NEW_SCRATCH/fixtures" "$NEW_SCRATCH/verified" --cpu 6
node verify.mjs "$NEW_SCRATCH/fixtures" "$NEW_SCRATCH/verified"
```
The small focused entry is `checked-scalar-wasm INPUT OUTPUT`; its
optional final argument is for the deliberately malformed local
test-only proof fixtures. Ordinary stock/native frontends serve only as
controls. This does not establish general Wasm typed lowering, a C/C++
score, or compatibility outside the verified proof cone.
