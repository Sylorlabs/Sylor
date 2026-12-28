# Reuse of repeated native field-type queries

Focused x86-64 compiler experiment on renamed-main snapshot
`b287e04fe118595f577f877fae29f70bb87a8133`. The prior
[shadow experiment](../field_type_shadow/README.md) found repeatedly
matching field-type queries across raw ZIR and native lowering. This
prototype avoids trusting ZIR for code generation. The first native
resolution remains authoritative; only an exact repeat may reuse its
result. It tests compile cost, not generated-program performance or a
full compiler bootstrap.

The measurement harness checks both arms use the same verified AST route,
produce byte-identical ELF files matching independently recorded stock
focused-driver output, and execute representative downstream native oracles.
Timed compiler processes use the same built driver in either `base` or
`memo` mode with counters disabled. Pairs are balanced by order and their
schedule is fixed. Small controls are batched instead of attributing
single-process startup noise to lookup speed. The median paired ratio and
its descriptive group-bootstrap upper bound are not evidence of general
release safety. There is no accepted regression budget and the bound is
not tuned after seeing results.

The encoder is real AArch64 encoder source built and executed as an x86 host
program, not a runtime benchmark versus C++. The optimizer and parser hold
out different compiler paths. Small controls include aggregate ABI, unusual
representations, no-repeat direct fields, deliberately excluded field paths,
and a capture that shadows the parameter's name. The native executable
should be byte-identical on all of them, independently of timing.

```sh
python3 -B measure.py /path/to/same-build-driver \
  --root /path/to/pinned/zag-poc --out /tmp/new-field-memo-pairs --cpu 4
```

## Independent work census (not timing)

`scan_census.py` reconstructs the exact member-prefix comparisons that
the old source path makes for the positively matched prior trace rows.
For the ARM encoder, 669 queries against six distinct fields account
for **1,943** member comparisons; a hypothetical exact-site memo that
hits all repeats could avoid at most **1,007**. The real ARM optimizer has
178 comparisons on 84 positive queries, with a repeat ceiling of 89.
The two real encoder fixtures share one implementation. The stable
schema alternative occupies just six declaration fields in the encoder
and four queried fields in the optimizer; a schema index has its own
construction, validity and access costs and was not substituted here.
Each old matched ordinary query textually initializes two dummy lists
before lookup; that is a source-level make-call count, not measured
allocator traffic. These data separate representational work from lookup
latency.

The paired stock-versus-boxed shadow also verified the four provided
synthetic *count* fixtures byte-for-byte, with each returning 42: 32
distinct source sites in value arithmetic produced 96 matched queries
(64 repeats), 32 value statements produced 64 (32 repeats), pointer
arithmetic produced 96 ordinary queries but no eligible positives, and
scalar arithmetic produced zero field queries. Those counts describe the
boxed shadow, not guaranteed hits in the lean active prototype.

The competing [borrowed-view resolver](view/README.md) passed a small
native extracted differential. It removes unnecessary representation
materialization rather than relying on repeat locality. It is an
independent candidate, not a component of the memo test.

## Memo admission and guard

The scratch driver freezes the post-expansion declaration vector for one
invocation and only activates the memo for ordinary original function
owners in the checked x86 AST route. It stores a normalized scalar answer
only after the legacy first-winning query resolved a direct by-value
formal with no special representation. Each retained row pins exact
owner, field expression, base expression, active formal and lexical
binding generation. Any binding change advances the generation; scope
exit and rebinding also retire formal bits. There is no negative caching.
The 512-slot direct-mapped table is allocated lazily. Full keys are checked
after hashing, so a collision evicts rather than aliases. These checks
rely on the finalized declaration and ordinary member expression remaining
immutable through native lowering. No claim extends to other compiler
routes, transformed or synthesized expressions, unfrozen declaration
metadata, or reuse between invocations.

`diagnostic.py` extracts the same guard from a prepared snapshot. The
seeded native probe correctly hit an unchanged field and rejected changed
base identity, owner, declaration count, a shadowed or restored
generation, and a rebound slot. A forced hash collision did not return
the evicted site's fact. Its stdout recorded four hits, four fills and
three stale refusals, with exit zero. Generated source SHA-256
`a2efa9776fc5c620ead31eb77480318adf3fcc8c6b640b2f22963ea223657b28`;
ELF SHA-256 `843e865fbf26d253028dbb1f7897d0753cb7293ae02463e023d9a4f62b4c1e10`.

The `base` arm in the shared binary still has inactive branches and the
new compiler metadata layout. This isolates switchable memo work; it
does not alone establish an end-to-end improvement over the stock
compiler. Counter runs are separate and untimed.

## Measured result and decision

The real encoder test skipped exactly **347 of 920** scoped legacy lookups
(37.7%); its independent encoder smoke using the same source implementation
skipped **347 of 865** (40.1%). The optimizer skipped **42 of 336**. The
compilation runs produced byte-identical native output. CPU 3 independently
checked 65 compiles across 13 cases in five modes (stock, count-off
base/memo and count-on base/memo); see `cpu3-validation.csv`. These
counted runs were not timed evidence.

For timing, one toggle executable on Xeon 8573C CPU 4 performed **1,048**
measured compiles and 22 preflights. Every measured ELF matched the
reference, and every block had a downstream native exit/stdout oracle.
Other research ran on other cores for part of the pass. Ratios are the
medians of paired memo/base wall times, not ratios of separate medians.
The short rows each contain eight-process batches in each arm.

| Workload | Wall change | Memo wins |
| --- | ---: | ---: |
| Real AArch64 memory-offset encoder | −3.84% | 4/4 |
| Real ARM optimizer | +3.20% | 1/4 |
| Parser | +2.22% | 1/4 |
| C/packed fallback | +11.61% | 2/8 |
| Aggregate ABI | +0.72% | 2/8 |
| Direct fields without repeats | +3.68% | 2/8 |
| Excluded field paths | −4.94% | 5/8 |
| Optional capture | +2.72% | 4/8 |
| Interleaved same-name fields | +3.69% | 4/8 |
| Pointer arithmetic, no eligible fields | +6.05% | 1/8 |
| Value arithmetic, repeat-heavy | −9.51% | 8/8 |

Encoder CPU time fell 3.54% by paired median. Encoder wall upper
descriptive ratio was 0.9806; parser/optimizer ratio bounds were 1.0445
and 1.0452, even without asking the small protected fixtures to pass.
Small-process overhead and noise are visible; the protected profile
was not preserved in these measured trials. No tuning of tables or
thresholds, and **no default change**. Next test the native borrowed-view
candidate as a separate A/B, since it can remove materialization on the
first query and on supported pointer paths without extra per-site state.

The separate CPU 4 counter campaign confirms why the optimization has
different opportunity across workloads: encoder 347/920 scans skipped,
optimizer 42/336, parser only **25/8,803** (0.28%). It also verifies
exact 64/96 hits for the repeated value arithmetic, 32/64 for the
statement form, and 0/96 for the pointer shape. These ratios explain
the available work, not the full timing difference; the cost of the
guards was not separately timed. See `counts.csv` for misses,
replacements, stale rows and native digests.
