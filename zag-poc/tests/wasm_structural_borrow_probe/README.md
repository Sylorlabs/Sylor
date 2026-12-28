# Structural admission for edition-2026 Wasm snapshot borrowing

**Checkpoint only: this structural candidate did not produce an executable.**
The once-bounded native compiler attempt exited 124 at 220.016337542 s.
No candidate Wasm, parser-event comparison, success claim or timing claim
exists for this structural guard.

This focused research probe asks whether the existing Wasm emitter can consume
a checked unit without reparsing under a **structural**, not fixture-byte,
rule. `base` calls the real `emit_wasm_dir` compatibility wrapper, including its
second parser invocation. `unit` calls `emit_wasm_decls` on the retained,
checked list. Both paths then execute the exact original Wasm emitter body.
The generator checks that original body byte-for-byte.

## Bound and witness

* Only strict edition-2026 roots, no resources, Script markers, aliases, externs
  or other top-level forms. An unqualified, same-directory `.syl` graph admits
  up to eight modules and sixteen edges (including transitive and diamond
  imports). The graph is checked against actual resolver records. Inputs and
  project/target environment are assumed stable during each paired compile.
* At most 32 ordinary defined `i32` functions, four `i32` parameters each,
  distinct immutable explicitly typed local lets, one terminal return.
  Expressions are decimal nonnegative i32 literals, exact lexical names,
  `+`, `-`, `*`, and exact-arity direct calls to an earlier admitted function.
  No assignments, annotation/effect/closure metadata, globals, nested control,
  unknown types, casts, or type inference. One preflight AST traversal with
  bounded depth/fuel counts visits. The bound is conservative, not a language
  specification.
* After production operator, arity and duplicate slices, the full pinned typed
  checker, and production effect checking, verify the same unit, exact list
  storage/length/capacity, and original declaration pointer ordering. A
  write-once dirty witness records every known AST write site in the pinned
  checker slices: eight expression/typed rewrites and the operator rewrite.
  This globally covers imported and root declarations alike. We audited the
  other focused verifier calls for AST writes. There is no second body walk,
  source hash, second lex, or equality inference through hash collision.
* Refuse operator metadata anywhere in the closure even if no operator edit
  occurs. An operator contract can change observable behavior (stock pinned
  Wasm 46 versus pinned strict native 42). If the real operator rewrite does
  occur, it independently sets the dirty witness. Test-only `mark` and `move`
  modes exercise sticky and declaration-order refusals after admission without
  publishing anything.

This does not run the whole normal CLI preparation chain (toolchain/Script
configuration, analyzer and publications omitted); no normal CLI, default,
or release edits. The experimental driver has one-shot diagnostic globals,
not a reusable/concurrent service API. Its source overlay is built as 2027
(both old and current manifest spellings for the checked-in seed); actual
compiled inputs are ordinary 2026. Two initial preflights stopped before
lowering with bounded, resolved manifest/root-storage issues. The single bounded full focused build timed out and emitted no ELF.
It used the seed’s edition-2027 path for diagnostic globals; the exact
phase of timeout and any cause beyond this route difference are unmeasured.

## Reproduce

From this directory, set `PIN` to the `zag-poc` folder of clean
`b287e04fe118595f577f877fae29f70bb87a8133` with its original Linux x86-64 seed.
Use fresh scratch paths `WORK` and `RESULTS` outside the checkout:

```sh
python3 run_build.py "$PIN" "$WORK" --cpu 2
python3 verify.py "$PIN" "$WORK/unit-borrow" "$RESULTS" --cpu 2
```

Use an available Linux CPU, Python 3, and Node with V8. The verifier
independently observes actual parser-entry markers and Linux inotify
read-bearing windows; those are separate metrics. It compares exact emitted
bytes with both the unborrowed focused and stock checked-in strict Wasm CLI,
then verifies expected V8 result against the strict pinned native run.
Refusals must preserve existing sentinel bytes and leave a missing output
absent. Source fixtures in the package are ordinary files, not generated
code baked into the compiler or a hardcoded candidate's whitelist.

## Follow-up seam (not implemented)

Keep witness scope caller-local, not a root global that forces the old seed
through edition 2027. Thread a sticky write pointer through tracked checker
mutation call sites and parser resolver joins, or test an exact no-AST-write
checker contract for the admitted cone. Do not repeat the timed-out build.
A smaller stand-alone guard test would not verify full checked-unit borrowing.
