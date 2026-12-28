# Exact, tag-only compiler-owned `node_code`

Research continuation of the exact origin checkpoint
`cabd3e538091eaad2df6d13b3257e588514c1ae8`, whose `ast-next` baseline
sources were compared byte-for-byte. This experiment is pinned to Sylor
main `b287e04fe118595f577f877fae29f70bb87a8133`. It uses a focused Linux
x86-64 raw-ZIR-verified native AST emitter; it is not a normal CLI change,
full typed checker, or bootstrap. No default changes and no general
pointer-derived switch admission.

Only the pinned `selfhost/ast.syl` owner `node_code(n:*Node) i32`
is eligible. Its ordered map has 26 singleton tag arms, syntactically
present but **unused** captures, and literal-only values. Break/continue
remain the existing zero fallback, not a native ordinal return. The
normal type, exact active parameter slot and original receiver AST are
retained. Source address lowering runs once, including the original
raw-access lowering route; the experiment leaves checked/sanitized/dynamic/object/v2
modes on legacy rather than claiming this driver exercised them.
The emitter preserves the old switch scratch reservation and the same
tag compare, arm literal and result code, but loads the tag word only
and never binds an unused payload.

The exact caller set is closed: the all-tag program takes the address of
28 inline initialized Node values, and the trace/pristine parser graphs
call only from `parser_mark` on actual parser-owned Node storage.
The driver proves exact root and every resolved import path plus captured
source byte contents against embedded references. Unknown, duplicate, or
missing modules and nonempty resource graphs are refused. The preparer
pins the exact allowed per-relative-file caller trees; it does not trust a
manifest merely because the manifest contains hashes. Original parser
owner and union pointers must have unique trusted origin records before
entering the AST bridge. After final generic expansion their exact
identities, unmangled unique names, ordered 28 variant/type entries and
native 29-word/232-byte/8-aligned layout must still agree. The source
function and exact site AST get independently rechecked. User inputs to
the **parser programs** remain normal runtime input; the driver may not
admit arbitrary programs supplied at **compiler-driver input**.

## Reproduce

Create two reviewed parser harness source closures via the parser oracle
package, preserving its trace and timed source files exactly; use its
`harness-closure.json`. Supply an external scratch folder used for all
temporary outputs. Use the origin `ast-next/tag-baseline.syl` (the generator
resolves its import from the supplied pinned directory; a pre-staged
equivalent also works). The three tag closure lines after `<root>` are
absolute paths to the pinned AST, standard list, and runtime source.
Create the captured-struct control using the linked `ast-next/prepare.py`.
```sh
mkdir -p "$SCRATCH"
printf '<root>\n%s\n%s\n%s\n' "$PIN/selfhost/ast.syl" "$PIN/std/list.syl" \
  "$PIN/std/rt.syl" > "$SCRATCH/tag.closure"
python3 prepare_verified.py "$PIN" "$FOCUSED_ROUTE_SOURCE" "$ORACLE/harness-closure.json" \
  "$TAG_FIXTURE" "$SCRATCH/tag.closure" "$SCRATCH"
python3 launch.py "$SCRATCH" "$PIN/znc" --cpu 2
python3 verify_trial.py "$SCRATCH" "$PIN" "$STOCK_FOCUSED_DRIVER" "$CAPTURED_CONTROL" --cpu 6
python3 decode_machine.py "$SCRATCH/verified/tags.base.elf" --volume "$SCRATCH/verified/timed.base.elf"
python3 decode_machine.py "$SCRATCH/verified/tags.tag.elf" --volume "$SCRATCH/verified/timed.tag.elf" --tag-only
```
The absolute proof paths in the research driver intentionally make it
specific to this staged tree; its build hash will vary on relocation.
The exposed tool accepts `INPUT OUTPUT base|tag [count]`. Optional counts
are `NT_TOTAL|source_gate|original_identity_gate|final_gate|emitted`.
Verification covers all tags, a real parser frontend in independent trace
and pristine forms, structural/captured fallback, foreign owner, source
identity and direct-ZIR exclusions. Runtime trace measurement is separate
from compilation with the seed-built focused driver. The first-stage
compiler built for this test should not itself be described as faster.

## Native evidence

The exact driver was built once, exit 0, in 285.281 seconds, SHA-256
`212ce36a52f8aa79666fb47794fff982138747594f9510779de2daf9bbce3fa0`.
Neither this build elapsed time nor the focused compiler process is used to
claim parser speed. In all-tag all 28 calls pass the exact result oracle,
including unlisted tags returning zero. Disassembly before the first
compare is 29 loads and 28 payload stores in base versus **one load
and zero payload stores** in tag; the sectionless function spans 1,821
and 1,165 bytes, respectively. Its bytes match uniquely within each
corresponding pristine emitted parser ELF.

All 40 actual compile/run checks across eight distinct inputs passed
(`stock`, `base`, `tag`, and counted forms of `base`/`tag`). Base
is always stock byte-for-byte. Count flags do not change emitted bytes.
The three approved inputs each record one certified tag-only site.
All refusal controls have zero gate counts and unchanged outputs,
including an exact-byte copy at the wrong path and a same-path innocuous
edit. The real parser fronts produce exactly the same output on the
pinned x86 backend source in both modes; fuller independent provenance
and runtime scorecards belong to the separate parser oracle lane.
The machine comparison matches the function bytes also in the trace
frontend, and both machine bodies reserve the same 472-byte fixed
stack area before their identical three callee-save pushes.
