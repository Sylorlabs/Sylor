# Independent Sylor frontend oracle and separate runtime benchmark

Source pin: `b287e04fe118595f577f877fae29f70bb87a8133`. This package is
for the exact `node_code` tag-only AST-bridge research slice, not a project
release artifact or a full-compiler benchmark. No candidate is part of this
package. The verified normal focused driver used to build standalone parser
consumers was SHA-256
`ce7fe6f1d1097fb9a0763c5cad91db2460dae6e7b528b1a92ab396375e7c17ca`.

## Reproduction

Use absolute roots/inputs due to module provenance, and **the same input
path for both modes**. Source trees are external scratch copies; source ast.syl
stays exactly pinned in trace and timing trees. Entry paths must match the
allowlist of the experimental driver. If moving the work directory, run
closure.py after prepare.py and repin/rebuild the candidate in that path.
Never treat the measured original path-specific stable IDs as portable goldens.

```sh
python3 -B prepare.py "$PINNED_MAIN" "$SCRATCH"
python3 -B closure.py "$SCRATCH" > "$CLOSURE_MANIFEST"
for role in trace timed; do
  input="$SCRATCH/$role/selfhost/research_parser_frontend.syl"
  "$DRIVER" "$input" "$SCRATCH/$role/base-count.elf" base count
  "$DRIVER" "$input" "$SCRATCH/$role/tag-count.elf" tag count
  "$DRIVER" "$input" "$SCRATCH/$role/base.elf" base
  "$DRIVER" "$input" "$SCRATCH/$role/tag.elf" tag
  # Check both routes are the same verified AST bridge. The candidate's
  # count must independently witness one admitted node_code/site only.
  # Check count and count-off ELF exact parity per mode before benchmarking.
done
python3 -B measure.py --root "$PINNED_MAIN" --fixtures "$SCRATCH/fixtures" \
  --base-trace "$SCRATCH/trace/base.elf" --tag-trace "$SCRATCH/trace/tag.elf" \
  --base-timed "$SCRATCH/timed/base.elf" --tag-timed "$SCRATCH/timed/tag.elf" \
  --out "$NEW_EXTERNAL_RESULTS" --cpu "$CPU" --check-only
```

Make a different new results directory and drop --check-only for paired
runtime. Use --reuse-preflight with the prior check-only result path to
revalidate the previously captured full traces instead of running them again;
the ELF SHAs and full input/oracle witnesses must match. --aa is for intentional A/A same-executable noise calibration, not a
candidate; normal measurement rejects identical base/tag artifacts. All
runtime module hashes found by the structural oracle are checked before and
after measurement. Separate native tag fixture from node-admission tests is
still needed for all 28 variants; this package verifies that compiler output
through actual parser source preserves their real stored origin data.

## Why the oracle is independent

The trace parser uses a second exhaustive Node **ordinal** classifier at each
original parser_mark, before in-place qualification/AST rewriting. It does not
call node_code to obtain the expected semantic code. No Node/NodeOrigin
definition changes. In addition to event records covering direct marks and
qualified clones, it emits actual final parser output: ordered imported module
paths/lengths, import edges including specifier spelling, resource rows, and
every origin's module/start/end/line/column/exactness/ID/current kind.
verify.py holds an independent frozen ordinal-to-stable-code map (including
zero for both unlisted break_/continue_ variants) and recomputes the wrapping
signed ID from raw module bytes and recorded coordinates. For exact rows it
independently computes source line and byte column from original file bytes,
checks half-open bounds and nonzero span length, and requires ordered traces
match byte-for-byte. Qualified clone tuples must have an earlier direct
witness; original and final variant can differ. The strongest fixture
requires exactly both left.n and right.n source slices to witness real
field-to-ID rewrites. Deliberate ID-bit, ordinal, coordinate and clone-ID
mutations each failed for the expected independent reason.

The instrumented correctness binary's extra switch/printing intentionally
changes its workload; never time it as the parser. The pristine parser
benchmark binary has no extra marks/trace events or extra AST copies. It
prints counts and samples the stored first/middle/last ID only after parsing.
All printed values agree with the full-trace oracle; same inputs and sampled
output are validated per timed process. Time includes fresh process startup,
reading actual main/import sources, parser work and a constant-size witness,
not frontend binary compilation, analyzer/backends, full bootstrap or
whole compiler runtime. There is no RSS claim from this Python preflight
runner. For conclusive timing use sufficiently many balanced CPU-pinned
pairs and A/A calibration before asserting a practical win or a protected
nonregression floor.

## Verified baseline

| Run input | Direct origins checked | Clones | Observed exact byte coordinates |
|---|---:|---:|---:|
| Current parser test plus imports | 37,143 | 0 | 37,143 |
| AArch64 memory-encoder contract plus imports | 12,174 | 0 | 12,174 |
| x86 encoder test plus imports | 12,083 | 0 | 12,083 |
| AArch64 optimizer test plus imports | 9,481 | 0 | 9,481 |
| Twice-qualified imported leaf | 33 | 4 | 37 |
| Comment-only zero-work floor | 0 | 0 | 0 |
| Rare variants and embedded resource | 14 | 0 | 14 |

This is 70,932 full rows, with real direct cases covering 27 of the 28
variant identities independently checked by the all-tag baseline. The
rare-variant fixture checks an actual captured #embed resource and the
unsafe/defer node origins. It also parses a `@link` row; that Node is
collected without parser_mark under the pinned parser, so its code is
covered separately by the all-tag fixture. The
qualified case has four clone paths and two real in-place kind changes; the
comment-only case executes no node_code calls but retains startup/normal
parser path. The existing baseline trace and pristine ELF SHAs in the
workspace were 6fc2ca0300d61196bb97ca6d2995062fcdd4f2b1f082eee6e918a79359937aa3
and 692e481ec8d7c488fc13f24b96a989f6329270e1a1bb737b74c085fd34d92089,
respectively. Hashes of trace output include absolute imported paths and
are useful within the pinned working environment only. baseline-summary.json
also counts the byte-path steps in the old stable-ID prefix routine;
memoizing a module prefix is an independent future experiment, not part of
the tag-only trial.
