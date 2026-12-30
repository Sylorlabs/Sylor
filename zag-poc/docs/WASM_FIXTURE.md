# Freestanding WebAssembly fixture checks

The native Wasm gate executes a fixed set of freestanding exports in a
small Sylor verifier. It builds [the same source](../tests/wasm_fixture/exports.syl)
as a named-export Wasm module and as a native macOS arm64 comparison.
Both results are checked against 36 known outputs.

The comparisons cover these cases.

- Decoded UTF-8 byte lengths for a direct string and a locally bound string.
- A scalar struct field named `len` and fresh typed zeros for omitted integer,
  Boolean and floating-point fields when a loop-local declaration shadows a
  populated record. The outer record remains visible after the loop.
- A `*f64` transform at nonzero linear-memory addresses. The input and a
  neighboring output sentinel are checked alongside the results.
- The frost crossing at 59% and then 60% cleared, with a second state kept
  independent.
- Fourteen cleanup observations spanning loop exits, nested block returns,
  name shadowing, effects in reverse registration order and live values.
  Unhandled error-union operations in this freestanding subset produce a
  compile-time diagnostic.

The backend binds a new Wasm local for each supported omitted scalar field.
The initializer writes its typed zero when the declaration executes. This
keeps a shadowing declaration from reusing the corresponding outer local.

## Run

Use a fresh Apple Silicon native compiler:

```sh
ZNC=/absolute/path/to/archimedes bash tests/wasm_fixture/run.sh
ZNC=/absolute/path/to/archimedes bash tests/run_native_wasm.sh
```

The gate builds the fixture in edition 2027. The test-only verifier uses
edition 2026 and Sylor's standard list package. It accepts the exact
freestanding section layout, i32 and f64 values, the fixture's structured
control and scalar instructions, and one linear-memory page for aligned
f64 access. Function calls use the emitted function and type indices.
Locals, operands, instructions, control frames, call depth, memory and
input size have fixed bounds. The verifier rejects an unsupported opcode
in a separate valid Wasm artifact and checks truncated input. The compiler
separately rejects named fixtures with an unsupported slice parameter or
a print import.

The fixture verifier covers only the fixed artifacts. The compiler CLI
continues to fail closed on Wasm `--run`.
