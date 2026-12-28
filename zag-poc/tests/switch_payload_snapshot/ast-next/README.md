# Compiler-owned Node snapshot admission: future controls, not a candidate

Pinned main `b287e04fe118595f577f877fae29f70bb87a8133`. The current
experimental snapshot trial only admits sealed, inline local union owners.
None of the compiler-owned pointer switches below is admitted by that trial.
These are baseline correctness and work-volume controls, not performance
or normal-compiler release results.

## Reproduce without rebuilding a driver

Use the previously verified focused x86-64 driver (SHA
`ce7fe6f1d1097fb9a0763c5cad91db2460dae6e7b528b1a92ab396375e7c17ca`).
It parses/validates the focused authority then emits on the verified AST-bridge
route; it is **not** the full CLI. Commands use absolute DRIVER, ROOT and OUT.
The output directory must be disjoint from ROOT.

```sh
python3 -B prepare.py "$ROOT" "$OUT" --volume
(
  cd "$OUT"
  for name in tag-baseline struct-baseline; do
    "$DRIVER" "$name.syl" "$name.elf"
    rc=0; "./$name.elf" || rc=$?
    test "$rc" = 42 || exit 1
  done
  cd volume
  "$DRIVER" selfhost/probe_node_volume.syl ./node-volume.elf
  for path in selfhost/parse_test.syl tests/aarch64_memory_offset_encoder.syl \
              selfhost/native/x86_test.syl selfhost/native/aoptimize_test.syl; do
    printf '%s\n' "$path"
    ./node-volume.elf "$ROOT/$path"
  done
)
python3 -B node_native_disasm.py "$OUT/tag-baseline.elf" \
  --volume "$OUT/volume/node-volume.elf" --disasm
```

`prepare.py` checks the exact current tree and three source SHAs. It also
checks that the isolated captured test contains the exact b287e04
cg_find_struct source body. The only structural difference in that test is
a minimal Cg with its decls field, not the full Cg ABI.
`baseline.log`, `source-pins.txt`, `native-tag-disasm.txt`, and `volume.log`
record the verified run. Both baseline ELFs exit 42.

## Earliest actual compiler site: tag-only node_code

`selfhost/ast.syl:172 node_code(n:*Node)` switches on `n.*`. All 26
listed arm captures are syntactically present but unused. Each arm produces
one closed integer literal. The Node has 28 variants: break_ and continue_
take the existing zero result because there is no arm or explicit else.
The result is a stable semantic/provenance code, **not** the native tag
ordinal; codes intentionally skip/reorder values. `parse.syl:245–257
parser_mark` calls it to form the stable ID of newly recorded origins.
`tag-baseline.syl` independently asserts all 28 results and native layout
sizes Node=232 bytes, StructDecl=120 bytes.

Admit exactly this original owner/site for a bounded AST-bridge experiment:
verify original module identity and pinned source/AST shape (not just the
function name/span); require the final owner and subject pointer's exact
resolved canonical Node union identity, normal regular x86-64 layout, one
evaluation of the original receiver with unchanged applicable access checks,
exact original ordered tag-to-constant map and explicit default zero. Confirm
all captures are locally unused (closed literal arms prove no reads/escapes).
Then only the tag is live: don't allocate/bind a payload snapshot. Skip
qualification/clones, new body effects, unknown tags/types/layout, or changed
source on the trial; checked/sanitized/object/foreign modes remain legacy.
Do not apply to other `*Node` parameters automatically, even if similarly named.

Fail-closed mutations to test before enabling: arm reads its capture; arm
acquires an effect; union/map layout reorder without renewed type evidence;
changed fallback semantics; same spelling in unrelated module; unknown
subject lowered via tag-name fallback; grouped/dynamic arms. Alternate
qualified and unqualified inputs and independently parse A→B→A in one
process if persistent plans are added. Neither pointer syntax nor an
authority-valid bit proves any of these conditions.

## Actual captured site: cg_find_struct

`selfhost/native/ncodegen_layout.syl:36` reads a declaration pointer out
of `Cg.decls`, switches on its Node, captures only `.struct_`, compares
the captured name, and copies the StructDecl value to caller storage on the
first matching name. Non-struct nodes need only the tag. This is a
**different trial** from tag-only node_code: a successful capture needs a
15-word shallow descriptor snapshot made immediately on entering the matched
arm, before the comparison and any writes. Keep the old frame reserve and
same lexical capture binding, no exposed original payload address. Verify
the first original struct declaration and selected payload width via exact
normal Node/StructDecl layout, not a guessed 15 or all variants' recursion.
The source declaration pointer only needs to stay valid from single original
evaluation through chosen copy. Parser/mk constructors allocate Nodes and
generic expansion copies original pointers into the declaration list; this
specific dispatch has no user-executed calls/rebinds/frees between tag and
selected snapshot. Later alias writes don't matter once the copy is taken.
No proof is made for global AST immutability or arbitrary user provenance.

The exact routine only copies the descriptor **value** into `out.*`;
it never exposes a pointer to the snapshot storage. Descriptor strings,
ArrayList backing, and Params still legitimately share underlying storage
with the AST. The isolated native fixture proves this via untouched output
on miss, first duplicate winner, isolation of descriptor-name mutation,
and aliasing of changed heap-backed Param through the shallow copy. Refuse
capture address/closure/defer escape, added wrapper/unknown calls, or any
runtime action before materialization. Do not weaken the local-owner
trial globally. A future compiler-internal certificate can match this exact
site and validate its selected payload; unsupported Node variants are
uncaptured, so they do not have to pass recursive payload safety checks.

The borrowed `cg_ordinary_field_type_view` is a separate follow-on: it
reads name/list descriptor and normalizes a field type string. Returning a
string backed by original AST text is not returning a capture address, but
prove that distinction and allocation/ownership of generic normalizations.
A borrowed tag or pointer alias is not interchangeable with shallow value
snapshot. Keep this capture experiment separate from any eager/demand
nominal descriptor index that avoids scanning declarations entirely.

## Verified work volume and honest timing boundary

This census instruments one occurrence: parser_mark sets an extra flag on
the exact NodeOrigin row it appends after its node_code call. Clones retain
zero and do not count. Modification is to NodeOrigin, **not** Node layout,
and the parser-only diagnostic is untimed. Native disassembly confirms the
old node_code body is byte-identical between the all-tag fixture and the
volume executable, with 29 inline Node qword loads before the first tag
compare, of which one tag remains in a register and 28 payload words go to
stack. It is the same executed baseline body in the census, not an
estimate of memcpy calls. The tag-only model removes 224 bytes loaded and
224 bytes stored per call:

| Input plus imports | Direct parser-mark calls | Modeled dead payload bytes, each of loads and stores |
|---|---:|---:|
| Actual parser test source | 37,143 | 8,320,032 |
| AArch64 encoder contract source | 12,174 | 2,726,976 |
| x86 backend test source | 12,083 | 2,706,592 |
| AArch64 optimizer test source | 9,481 | 2,123,744 |

This is machine-instruction work, not observed cache/DRAM traffic or time.
Both allocation and scanning still matter. Test tag-only with one exact
lowering route, emitted instruction/load-store delta and every stable ID
or output oracle; hold original no-match, captured tiny, and full-width
captured controls. The first useful timing is a parser-only executable
emitted from pinned actual parser source by each verified candidate
compiler arm, checking identical provenance summaries/input checksums.
This measures actual compiler frontend code as a workload, not full
compiler wall time or generated user-program speed. A focused driver built
by the old seed still executes old snapshots until the candidate emitter
compiles the driver/helper itself. Do not claim self-compiler wall speed
without that second-stage artifact and provenance. No full bootstrap or
candidate compilation/measurement was run here.
