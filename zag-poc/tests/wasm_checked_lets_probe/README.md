# Checked scalar Wasm: immutable explicitly typed lets

A separate unshipped experiment on Sylor main
`b287e04fe118595f577f877fae29f70bb87a8133`, extending the earlier
single-return checked scalar probe
(`driver.syl` SHA `81b7cba7a6e809691d40fee587ebae7160e2c0fc6f05d9a5b7c1a3b084918870`).
No change to the pinned parser, type checker, ZIR producer, Wasm
backend, ordinary compiler options, or defaults.

## Binding contract

This path calls the real parser once, runs existing shared typed and
effect checks on *that* compilation unit, and consumes verified raw
ZIR from it. The validator independently walks the exact root source
nodes and actual SSA operations together. It now admits at most eight
top-level lets followed by the original single return. Each let needs
an explicit supported type, an initializer, unique non-shadowing name
and exact declaration origin. No annotated/global locals, assignment,
nested scope, forward visibility, unsigned/mixed widths, casts, calls,
literals or import is introduced. Bool lets must be formed from the
already-verified canonical predicate values; bool parameters remain
outside the proof.

The existing raw ZIR producer does not materialize storage or a new
definition for immutable lets. After proving an initializer's source,
type, opcode and exact existing SSA operands, the validator publishes a
declaration-to-existing-SSA-slot ledger entry to later expressions only.
An alias of a parameter or prior local adds **no Wasm value or
instruction**. A computed initializer contributes only its existing ZIR
steps, validated once; later use reuses the exact SSA slot. The backend
reads this checked tape, not a new AST or guessed types. The source
ledger cannot cause a forward/self reference or shadow: those cases
refuse instead of creating, rescanning or guessing an identity.

The verifier returns spelled-out early reasons such as
`local-type-required`, `local-initializer-required`, `local-shadowing`,
`local-declaration-metadata` and `body-not-immutable-let-prefix`. A
denied cast or erased unary initializer reports
`local-initializer-ssa-mismatch`. Raw incomplete authority is an earlier
gate (`refusal 11`) for unsupported inferred/unknown source relations
such as the forward/self and mismatched-width controls; a production
diagnostic would still need to surface the corresponding source error.

## Decisive control

Both four-let and eight-let spellings of `(a+b)<b` emit the **exact
same bytes** as the inline source in this image and in the predecessor
prototype (`e740b4fc5c01180a23ce4a07aa5b90d0bff9131d71f176034a523d02953e318b`).
The two-alias parameter-return case exactly matches direct parameter
return and decodes to only `local.get 1; return; end`, with zero
additional machine locals. The predecessor refuses the let-heavy input;
the current path accepts it without adding instructions for the
aliases. Numbered status witnesses mean
`WZ_LETS|verified_let_declarations|pure_aliases|checked_IR_steps`.
Diagnostic-on and diagnostic-off compilation yield byte-identical Wasm.

All seven positive fixtures ran 1,135 dynamic inputs **per backend**
in Node V8 and ordinary strict native x86, including actual signed
wraparound, reused SSA locals, and canonical bool lets. The inline and
let-heavy wrap witness each has the same 36 real sign/wrap
counterexamples. Seventeen source refusal cases and ten intentionally
corrupted real IR/authority inputs emitted no artifact. In the
`rebind-local` mutant, a valid already-defined signed i64 parameter
replaces the expected initialized let's SSA result. Def-before-use
and physical type still agree, but the exact source binding proof
rejects it. The other mutations include wrong origin/type, bad
predicate/return, undefined/duplicate SSA, incomplete authority and
a forged transform status.

The strict native CLI served only as a reference executable producer.
We did **not** wire or verify ordinary production
`znc --target wasm` selecting this new path, its full target-specific
pipeline, or a self-host/bootstrap. No parse-time or runtime speed
claim is made: this is evidence for the single-snapshot handoff and
zero extra materialization in the exact alias cases. V8 is the engine
correctness gate, not a deployed browser application.

## Reproduce

Use a clean pin's `zag-poc`, an external scratch directory, and the
registered executable built by the prior checked-scalar package.
```sh
python3 build.py "$PIN" "$NEW_SCRATCH" --cpu 2
python3 fixtures.py "$NEW_SCRATCH/fixtures"
python3 check.py "$PIN" "$NEW_SCRATCH" "$NEW_SCRATCH/fixtures" \
  "$PRIOR_CHECKED_SCALAR_DRIVER" "$NEW_SCRATCH/verified" --cpu 6
node verify.mjs "$NEW_SCRATCH/fixtures" "$NEW_SCRATCH/verified"
```
To regenerate the exact checked-let source and diff instead of using the
included driver, run
`python3 extend.py PRIOR_DRIVER_SOURCE NEW_PATH/driver.syl` in external
scratch. The build script expects its `driver.syl` beside it. The
focused build inputs, strict stock/native comparisons and exact artifact
hashes are recorded in `source-pins.json`, `build-provenance.json`,
`compile-proof.json`, and `v8-proof.json`.
