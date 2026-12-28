# Same-image, copy-only `node_code` attribution

This is a focused x86-64 Sylor control on
`b287e04fe118595f577f877fae29f70bb87a8133`.
It changes neither stock compiler defaults nor the parser's module-prefix
calculation. Runtime parser sources are the exact stock parser or its
existing observer-only trace companion; the prefix-reuse experiment is
not part of either emitted mode. No whole compiler self-host or C/C++
runtime claim.

The known parser-owned function is already proven to return stable
literal codes for its 26 one-tag arms, with zero for the unlisted
break/continue tags. The exact prior source closure and ownership proof
still applies except for the small, generated, byte-pinned root entries
that choose the experiment mode. The emitter rechecks formal and owner
identity, native Node layout, and each binder through the existing
native type resolution. A scalar binder is refused: only an aggregate's
address-only binder is safe at this shared join. The full and trim paths
evaluate/dereference the same original receiver exactly once, load/store
the tag once, use one root-global branch, and share the old frame, literal
result/default control flow, and *all* original capture LEAs/binds. No
capture can observe payload bytes in the closed literal-only body.

Runtime one-byte flags `0` and `1` select full payload replay and skip
of the 28 payload word copies respectively. `2` and `3` both select
full replay, matched-argv A/A controls interleaved with A/B per case.
The exact same pristine ELF, code addresses, argv0, argc, and input
paths run both modes. A separate observer-only ELF has real native
counters for path use. None are present in the pristine timed image.
This deliberately measures the copy difference plus the branch
direction, not the earlier whole tag transformation's additional
capture-binding removal, changed register allocation, or separate ELF
layout. The copied payload is still within the exact old reserved
scratch and no source pointer is aliased into a capture.

## Reproduce

Use the earlier node-tag package directory containing
`prepare_verified.py`, `native_rules.syl`, and `source_gate.syl`, and the
original parser-node-oracle harness manifest. Preserve its trace and
pristine module paths and exact bytes. Pass the pinned all-tag fixture
and its verified import closure (the first line is `<root>`, followed
by the absolute pinned `selfhost/ast.syl`, `std/list.syl`, and
`std/rt.syl` paths). Supply a new external scratch directory.
```sh
python3 prepare_toggle.py "$PIN" "$FOCUSED_ROUTE_SOURCE" "$HARNESS_CLOSURE" \
  "$TAG_FIXTURE" "$TAG_CLOSURE" "$PRIOR_NODE_TAG" "$NEW_SCRATCH"
python3 launch.py "$NEW_SCRATCH" "$PIN/znc" --cpu 2
python3 verify_toggle.py "$PIN" "$NEW_SCRATCH" --cpu 6
{
  python3 machine.py "$NEW_SCRATCH/verified/timed.elf"
  python3 machine.py "$NEW_SCRATCH/verified/trace.elf" --trace
  python3 machine.py "$NEW_SCRATCH/verified/tags.elf" --trace
} | tee "$NEW_SCRATCH/verified/machine.log"
python3 measure_toggle.py "$PIN" "$ORACLE" "$RUNTIME_FIXTURES" \
  "$ALREADY_VERIFIED_STOCK_PROOF" "$NEW_SCRATCH" "$NEW_SCRATCH/evidence" \
  --cpu 7 --pairs 16 --tiny-batch 12 --seed 2339
```
The runtime inputs are the same seven fixtures and exact paths as in the
earlier stock parser provenance proof, not the compile-time source
allowlist. The previous prefix wave's already-verified *stock* traces
are valid controls for this step: use its fixture directory and
`provenance-verified` outputs. The measurement runner checks all four
flags against those original ordered bytes plus exact mode counters and
all pristine summaries before it launches timings. Both paths use the
same fresh process workload. Startup and parsing are measured together,
not cold disk caches. The branch cost is not removed; the full/full mode
contrast bounds mode-asymmetry and process noise in this campaign.

## Verified result: the isolated copy change did not improve parser wall time

A single compiler build exited 0 in 261.968 s; that is provenance, not
a compilation-speed comparison. Its emitted shared pristine parser was
`85de9366c264adfb5ca64a1772668b858ce322e4942801c43cd3821da4daf0f9`;
the traced frontend was separate. Counted and uncounted compilation
outputs were byte-identical. All 28 ordinal outcomes passed on all four
flags. Two same-owner source-proof negatives (same bytes under another
path, and changed bytes under the same path) retained exact legacy
output and never emitted mode counts.

Machine inspection isolates the common tag read and original 26
address-only binds, original dispatch/tag order, and same 472-byte
reserved frame. In the pristine binary, the selector's branch target
`0x4002de` skips exactly 28 eight-byte payload loads and 28 scratch
stores. It does not skip evaluation, the tag read or any common binder.
Across the seven correctness cohorts, each flag reproduces **70,932**
complete ordered stock provenance records (70,928 direct marks, four
clones) and each pristine summary. The trace recorded all real marks
taking their designated full or trim branch; empty counted zero for all
four flags. This implies 1,985,984 avoided payload word reads and the
same number of stores across one copy of this cohort; this is a model
from verified marks and emitted instructions, not retired-instruction
or memory-traffic measurement.

CPU 7 (Xeon Platinum 8573C), 2,560 checked fresh-process results, 16
balanced interleaved A/B and 16 A/A pairs per input. Table is median
paired wall ratio of the later-named mode over the earlier-named mode;
lower is faster. Brackets are the bootstrapped 5th and 95th percentiles
of the paired median, not corrected for multiple workloads. The absolute
delta is the median paired difference per process, not the difference
between separately computed medians.

| Runtime parser input | Trim/full | A/B 5th–95th | Trim wins | Paired Δ (ms) | Full/full A/A | A/A 5th–95th |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Actual parser test | 1.000 | 0.946–1.024 | 8/16 | -0.012 | 0.983 | 0.977–1.025 |
| ARM encoder | 0.992 | 0.949–1.066 | 9/16 | -1.596 | 1.014 | 0.986–1.034 |
| x86 backend | 1.042 | 0.970–1.058 | 7/16 | +8.422 | 0.993 | 0.911–1.015 |
| ARM optimizer | 0.980 | 0.942–1.053 | 10/16 | -3.738 | 1.033 | 0.960–1.068 |
| Qualified | 1.036 | 1.004–1.114 | 5/16 | +0.148 | 1.053 | 0.945–1.107 |
| Empty | 1.121 | 0.967–1.234 | 5/16 | +0.112 | 0.955 | 0.897–1.128 |
| Variant/embed | 1.014 | 0.928–1.104 | 8/16 | +0.021 | 1.014 | 0.936–1.190 |

The largest case is practically tied even though its per-arm
unpaired medians differ (630.884 vs 604.748 ms). Empty has no marks to
take either measured node-code path and still moves in both contrasts.
Qualified's slowdown point estimate is comparable to its full/full A/A
drift. x86 trim CPU ratio is 1.042×, with the wall bound crossing parity.
The current campaign bounds repeatable gains poorly and does not
establish a protected no-loss floor. **No default change.** The earlier
whole transformation also removed binders and changed register/code
layout; this control neither attributes earlier timing to payload copies
nor disproves every possible effect of that larger transformation.

Raw samples are stored in `process.csv.gz`. The earlier
[whole tag-only transform](../node_code_tag/README.md) supplies the exact
source gate and parser oracle inputs, and the
[source-ID reuse experiment](../parser_origin_prefix/README.md) includes
reproduction of the previously validated **stock** traces. The latter
candidate is not included in the timed images here.
