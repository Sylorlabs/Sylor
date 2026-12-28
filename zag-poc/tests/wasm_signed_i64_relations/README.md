# Browser-target WebAssembly: signed i64 relational opcodes

Pinned Sylor main `b287e04fe118595f577f877fae29f70bb87a8133`.
The old shared i64-opcode table used the wrong comparison opcodes:
equality became a signed less-than, inequality became unsigned
less-than, and the ordered cases selected other comparisons. `>=`
emitted `f32.eq` for two i64 stack values, so V8 rejected the module.
The exact signed codes are from the
[WebAssembly Core Specification's binary instruction table](https://www.w3.org/TR/2026/CRD-wasm-core-2-20261012/#binary-instr).

| Relation | Stock opcode | Fixed opcode | Stock wrong of 169 | Patched V8 / strict native |
| --- | ---: | ---: | ---: | ---: |
| `==` | `0x53` | `0x51` | 91 | 169 / 169 |
| `!=` | `0x54` | `0x52` | 78 | 169 / 169 |
| `<` | `0x55` | `0x53` | 156 | 169 / 169 |
| `>` | `0x57` | `0x55` | 169 | 169 / 169 |
| `<=` | `0x59` | `0x57` | 156 | 169 / 169 |
| `>=` | `0x5b` | `0x59` | V8 validator rejection | 169 / 169 |

The patch selects the corrected table only when **both** operand type
queries and **both** actual operand lowering results are `i64`, and
the operation is one of the six comparisons. It preserves evaluation
order, emits the i32 predicate, and changes only one opcode byte in
each of the eight corrected fixture modules. It adds no casts, no
widening or general signedness inference, and does not modify the
shared fallback table or any arithmetic.

Each Wasm comparison main consumes two actual i64 parameters, passed
as V8 BigInts. A separately generated strict native x86 runner contains
the identical predicate body, takes decimal argv, and checks both
parsed operands by printing them back exactly. Inputs include the
adjacent signed extremes, high-bit-only differences, opposite signs,
and values with equal low 32 bits. No unsuffixed wide Sylor literal or
JS Number is used to feed the signed-i64 test. Call instrumentation
proves both operands are evaluated once, in order (another 169 cases
per backend). A typed-local `i64` assigned from dynamic arithmetic
naturally re-enters the signed-comparison gate and passes its own 169
cases, including an overflow edge. All direct and typed-local
comparisons run without calling a host import; only the explicit
call-order fixture is allowed to print its operands.

Five valid holdouts (`i32`, `f32`, `f64`, i64 addition and passthrough
call) preserve exact bytes and pass 485 V8 semantic checks. Three
additional byte-identical scope controls preserve preexisting behavior
in unsigned, mixed-width, or not-yet-proven wide-arithmetic expressions.
They are not claimed correct: unsigned `>=` and the inlined arithmetic
case still fail stock/patched validation, and mixed-width behavior is
not addressed. The wide-literal and preceding narrowing issues are
separate.

The only changed production file in the research patch is
`zag-poc/selfhost/native/wasm.syl`. The exact patch, without a
comparison selector or a narrowing patch, was compiled through the
pinned seed to a focused program invoking the real `emit_wasm_dir`
interface. `prepare.py` verifies both the Git pin and original bytes
and reproduces the recorded unified diff. The ordinary pinned CLI
in strict mode supplies both the native executables and baseline Wasm.
This is a V8 browser-engine format/semantic verification using Node,
not a browser UI test, deployment, full compiler rebuild, or default
change.

## Reproduce

Set `PIN` to the clean checkout's `zag-poc`, and `NEW_SCRATCH` to a
new directory outside the repository. From this test package:
```sh
python3 prepare.py "$PIN" "$NEW_SCRATCH"
cmp i64-signed-comparisons.patch "$NEW_SCRATCH/i64-signed-comparisons.patch"
python3 launch.py "$PIN" "$NEW_SCRATCH" --cpu 2
python3 fixtures.py "$NEW_SCRATCH/fixtures"
python3 emit_verify.py "$PIN" "$NEW_SCRATCH" "$NEW_SCRATCH/fixtures" \
  "$NEW_SCRATCH/verified" --cpu 6
node verify.mjs "$NEW_SCRATCH/fixtures" "$NEW_SCRATCH/verified"
```
See `source-pins.json`, `build-provenance.json`, `artifacts.json` and
`v8-proof.json` for the exact source hashes, seed/emitter identities,
compiler outputs and V8 version/results. No binaries are included.
