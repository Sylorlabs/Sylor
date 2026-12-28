# Checked-unit borrowing: focused Sylor Wasm experiment

This is a bounded counterfactual for the real duplicate root/import parse before
Wasm emission. It is not a new grammar, optimizer, normal CLI route, bootstrap,
or performance claim. Both modes use one focused native driver executable and
the same real Wasm emitter body post-parse. These are not two independently
assembled implementations.

* `base` takes the legacy compatibility wrapper `emit_wasm_dir` after checking;
  the wrapper reparses the retained root bytes, resolves imports again, and
  calls `emit_wasm_decls`.
* `unit` passes only the checked unit's existing `decls` array header to that
  same body. The live unit and its owned parsing/normalization/import data stay
  in scope until synchronous encoding/writing finishes. It does not reopen
  imports, deep-copy declarations, or change emitter instructions.

Both run the real 2026 edition gate and parse into one `CompilationUnit` before
the common verifier subset: exact slices of production operator lowering,
arity and duplicate checks; the full pinned `typed_check_program`; effect
analysis and `report_violations`. This focused process does not run the complete
`znc_check_prepared_unit` closure: toolchain verification, Script
settings/checking, advisory/lint analysis, semantic publication and CLI
orchestration were deliberately not imported. Direct borrowing is admitted only
for the two **exact fixture source sets**, strict profile, no resources, and the
expected retained root/leaf module and import records. In particular, this is
not a rule saying that arbitrary verified 2026 ASTs retain the same meaning as
a fresh parser output.

The generated `pilot.patch` touches the scratch files only. It extracts the
unchanged original emitter body (generator independently checks byte equality)
and inserts a diagnostic at actual `resolve_src` entry, before normalization.
The independently read-bearing Linux inotify open/access/close windows are I/O
observations, not a substitute for the parser-entry events. Assertion tests
also verify output precondition/postcondition, including invalid source
without an existing destination and with an existing sentinel. Scratch marker
stderr is not part of compiled Wasm.

## Verified against checked-in strict CLI and V8

| Case | Focused base → unit parser entries | Result |
| --- | --- | --- |
| Root + unqualified sibling | Root 2 → 1; sibling 2 → 1 | Exact 118-byte Wasm in both modes and stock strict CLI; V8 and stock strict native return 42 |
| Single file | Root 2 → 1 | Exact 101-byte Wasm across output modes; V8 and stock strict native return 42 |
| Ill-typed sibling | One each; no emitter entry in either | Both focused and stock routes exit 1 with E0203 |
| Changed, valid sibling | Base reopens/reparses it; unit stops after checking | Real stock/base Wasm and stock native return 63; unit exits 5 |
| Valid but unknown root | Base reparses; unit stops after checking | Real stock/base Wasm and stock native return 43; unit exits 5 |
| Primitive operator contract | Base reparses; unit stops after checking | Stock/base Wasm return 46, stock native returns 42; unit exits 5 |

For root + sibling, independent inotify shows 2 → 1 sibling read windows and
1 → 1 focused root read windows, even though actual root parse entries drop.
The wired stock CLI reads root twice by default and once with `--no-analyze`,
while sibling stays twice in both modes. Both stock routes yield the same bytes.
The operator result is an important **non-equivalence**, not a gain:
the production checker rewrites the typed operator call in its syntax tree.
Reparse loses that rewrite, so a transparent substitution cannot simply assume
all of its checked AST transformations are semantic no-ops in the Wasm
backend. No change to the production operator path is proposed here.

## Reproduce

From this directory, with the original unmodified Sylor checkout
`b287e04fe118595f577f877fae29f70bb87a8133` at `PIN` (its `zag-poc` dir) and
fresh external `WORK` and `RESULTS` paths:

```sh
python3 run_build.py "$PIN" "$WORK" --cpu 2
python3 verify.py "$PIN" "$WORK/unit-borrow" "$RESULTS" --cpu 2
```

Use the checked-in Linux x86-64 seed (pinned SHA in the build script), Python 3,
Node/V8, and an available CPU number. Verified Node v24.24.0 and V8
13.6.233.17-node.66. Compiler was built once in 83.496505 s (this is **not**
a benchmark). `build-provenance.json` carries source and compiler SHA pins;
`verification.json` captures per-route hashes, engine outputs, actual parser
entries, diagnostics and I/O counts. Imported golden Wasm SHA-256:
`321f7139dbce78cc6ecaf5a1bd557c50f7426427ceeabfa5f293a7a87894a435`.

A general route still needs a demonstrated full prepared-verifier integration
and agreements about effects of its AST rewrites, diagnostic ownership,
supported edition/profile and cache/toolchain policy. This probe changes no
default and supplies no timing data for the ordinary CLI.
