# Self-host memory policy

Native compiler fixpoint tests are memory-intensive and must not endanger an
interactive Linux workstation. `tests/run_native_memory_regression.sh` is the
authoritative bounded measurement harness. A normal invocation only probes the
safety controls and does **not** compile anything.

## Normal bootstrap guard

`bootstrap.sh` always runs its three compiler generations sequentially and
requires stage 2 and stage 3 to be byte-identical before replacing the trusted
seed. On Linux with a usable systemd user manager, each compiler process runs
in a transient low-priority cgroup with swap disabled. The automatic
`MemoryMax` is the smaller of 60% of physical RAM and current
`MemAvailable - 2 GiB`; bootstrap refuses to start when that leaves less than
1 GiB. `MemorySwapMax` is zero by default.

Set `ZAG_BOOTSTRAP_MEMORY_MAX_BYTES` to an explicit reviewed byte ceiling. An
explicit ceiling is fail-closed: bootstrap rejects it if the user cgroup cannot
be created. `ZAG_BOOTSTRAP_MEMORY_GUARD=off` is the deliberate escape hatch for
an environment where the operator has supplied equivalent isolation. When no
explicit ceiling is requested and user cgroups are unavailable, bootstrap
reports that fact and preserves the pure-Sylor build path without pretending it
was cgroup-protected.

On a memory-constrained interactive host, an operator may explicitly set
`ZAG_BOOTSTRAP_SWAP_MAX_BYTES` to let only the compiler cgroup spill a bounded
amount to already configured swap. The RAM ceiling remains hard, the stages
remain sequential, and the selected swap ceiling is printed before compilation.
This is a workstation-safety escape valve, not a no-swap memory certification.

Each compiler generation is also bounded by
`ZAG_BOOTSTRAP_STAGE_TIMEOUT_SECONDS` (default `3600`). A timeout fails the
bootstrap before any generated compiler is installed and identifies the stage
in the log; set a larger reviewed value only when the current source graph and
host load justify it.

Long stages emit a bounded progress line with elapsed seconds and the wrapper
RSS every `ZAG_BOOTSTRAP_HEARTBEAT_SECONDS` (default `30`). The independent
empty-`PATH` reproducibility gate uses the matching
`ZAG_SELFHOST_HEARTBEAT_SECONDS` variable and bounds each stage with
`ZAG_SELFHOST_STAGE_TIMEOUT_SECONDS` (default `3600`). Interrupting either wrapper kills
its active stage before temporary outputs are removed, so a timed-out or
cancelled attempt cannot leave an orphaned compiler consuming the workstation.
The daemon is compiled from the same candidate fixed-point compiler before
that compiler is installed, so a failed daemon build does not leave a new
compiler paired with an older planner.

This guard protects routine self-hosting; it is not a peak-memory
certification. Use the regression harness below for recorded stage-by-stage
process RSS, cgroup RAM and swap peaks, timeout, and fixpoint evidence.

## Measured regression gate

The heavy run requires all of the following:

- a working systemd user manager with cgroup v2 memory control;
- active `earlyoom` protection (the harness never stops or changes it);
- GNU `time` for an independent peak-RSS measurement;
- explicit `ZAG_RUN_HEAVY_MEMORY_GATE=1` consent.

Each self-host stage runs sequentially with low CPU and I/O weights, positive
nice priority, a hard runtime timeout, and a hard memory limit. Cgroup swap is
disabled by default. An explicit `ZAG_SELFHOST_SWAP_MAX_BYTES` is recorded in
the report and proves only a bounded-swap functional/fixpoint run, not the
default no-swap memory profile.
The requested default ceiling is 16 GiB, but the effective hard limit is the
smallest of that ceiling, 60% of physical RAM, and current
`MemAvailable - 2 GiB`. The working-set regression budget is the smaller of
the requested budget and 90% of the combined RAM plus explicitly allowed swap
limit. It compares cgroup `memory.peak + memory.swap.peak`, while retaining
process RSS as a separate diagnostic. This matters on a 16 GiB workstation: a
nominal
16 GiB cgroup is not protective because global reclaim can kill unrelated
applications before the compiler reaches it. Override the ceiling, budget,
25–75% physical-memory share, or the 2 GiB workstation reserve only with
reviewed machine-specific policy:

```bash
tests/run_native_memory_regression.sh --probe
ZAG_RUN_HEAVY_MEMORY_GATE=1 tests/run_native_memory_regression.sh
```

The TSV report contains process RSS plus cgroup RAM, swap, and combined
working-set peaks for every compiler generation. A stage fails if compilation
fails, systemd kills it, the timeout expires, its combined RAM-plus-swap peak
crosses the budget, or the generated compiler fails the byte-for-byte fixpoint
comparison. It records requested and effective RAM limits, the swap allowance,
and the workstation reserve, so a clamped workstation run cannot be mistaken
for a 16 GiB certification.
Unsupported cgroup environments exit 77 rather than pretending the memory gate
passed.

This is a process-level regression measurement, not allocation provenance.
Compiler-owned phase/allocation accounting must be emitted by the self-hosted
compiler and compared with this operating-system witness. The optimizer may use
those facts to recommend arena release, buffer reuse, and copy elimination in
its own compiler sources, but it must not silently rewrite explicit allocation
or weaken correctness to meet the budget.

Never disable `earlyoom`, silently enable swap, or run self-host stages
concurrently to make this gate pass. Prefer reducing retained compiler state or
allocation volume. When bounded swap is deliberately selected for workstation
safety, record it and do not present that run as no-swap certification.

## Native-codegen temporary ownership

`selfhost/native/ncodegen.syl` has a deliberately narrow compiler-memory
release boundary. It releases only `ArrayList` backing allocations that are
created and consumed entirely within native code generation:

- per-function pre-scan indexes (`seen`, local type maps, and function-return
  maps) immediately after frame sizing;
- per-function lowering environments after the epilogue has been emitted;
- transient argument-slot arrays used while emitting direct, indirect, and
  interface-dispatch calls;
- synthetic call argument/type-argument containers after their lowering pass;
- top-level symbol, runtime-use, and dynamic-name indexes on both normal and
  no-`main` exits.

Those releases never free AST nodes, parsed declaration lists, or source/type
text stored in the arrays: those values are borrowed and remain owned by the
parse/expansion lifetime. The codegen pass also intentionally leaves generic
expansion output, parsed embedded-runtime declarations, synthetic AST nodes,
and lookup-result placeholder containers alone where ownership may be shared
or replaced by an AST result. This is a retained-container reduction, not a
claim of whole-compiler leak freedom or general allocation provenance.

## Typed-flow temporary ownership

Edition-2027 ownership, stack-address, and borrow checks clone compiler-only
`ArrayList` state at control-flow branches. A join creates a fresh backing
array, releases the superseded destination and all unselected branch clones,
and transfers only the joined container to its caller. Per-function flow
tables, owner-summary fixed-point temporaries, declared-name indexes, and
expression/machine-check environments are released when their analysis ends.
The names and types stored in these containers remain borrowed AST/source
text; this boundary does not free them or claim ownership of diagnostic/type
strings whose provenance can be mixed.

The edition-2027 aggregate-provenance flow follows the same rule. Branch,
loop, and switch states are cloned into owned backing arrays, joined into a
fresh may-state, and freed before replacement. Field-path and provenance-root
names are borrowed from the AST; the pass never frees that text.

`tests/check_optimizer_memory_hygiene.sh` statically guards these ownership
boundaries. The heavy regression harness remains the only evidence for actual
RSS behavior; static guards cannot certify peak memory or absence of leaks.

## Legacy strict parser preparation

The compiler can use its lexer tokens directly as the source-span index for
legacy strict input when the source is valid UTF-8, no lexical masking is
needed, and every token fits on one physical line. The complete CST would
retain those tokens in the same order and omit the EOF sentinel. This path
avoids materializing CST lines, layout events, recovery and token records.
Edition-2027 layout validation, Script, possible interpolations and
multiline tokens still use the full CST. On the multiline fallback the
already lexed token backing can be reused. Token spellings keep their
original backing and lifetime.

Node IDs use the same arithmetic and byte spans. The parser computes the
module-path prefix once, then applies the span and node-kind suffix for
each node. Lexer keyword buckets require an exact spelling match and retain
the original token kinds and offsets.

On Apple M5, [ten alternating pairs](../benchmarks/apple-silicon-2027/selfhost-parse.tsv)
rebuilt identical input from `8633392` in one directory with an empty
`PATH`. Each build used `selfhost/native/znc.syl --target macos-arm64`
with `--no-zagd --no-analyze --no-foreground-cache --archimedes-report`.
The previous and candidate compilers have SHA-256 prefixes `9480c0123eecb5a1`
and `ea1719eb8912c3a9`. Output executable bytes matched within each pair.
These medians describe compilation on one machine. The candidate took
less wall time in all ten pairs.

| Metric | Earlier | Candidate |
| --- | ---: | ---: |
| Parse phase | 659.5 ms | 425 ms |
| Whole build | 4.98 s | 4.79 s |
| Retired instructions | 99,569,445,497.5 | 94,741,641,175 |
| Peak RSS | 420,364,288 bytes | 418,496,512 bytes |

A small strict import graph and tiny 2027 applications, including a
checked build, also produced matching images. Their wall times were
indistinguishable at the timer's 0.01-second resolution. The preparation
gate compares source spans, node IDs, diagnostics and semantic records.

## Repeated Mach-O emission

The Apple Silicon writer now frees temporary signing, UUID, bind and final
image buffers after their last use. A separate process can exercise this
writer directly, independent of parsing and lowering.

```sh
MACHO_WRITER_TIMING=1 ZNC=./archimedes bash tests/run_macho_debug_writer.sh
```

On an M5, two runs of 40 signed images from one process (256 KiB of
instructions and 8 KiB of data per image) reached 51,658,752 resident
bytes before the change and 2,162,688 after. Elapsed times were 1.94
and 1.92 seconds before, 1.94 and 1.93 after. The final images had the
same SHA-256 digest, `7f48b7efbe061bfc638746e21411b044ef8dc5362cf59ae7754f6458e57aed5f`.
This measures buffer retention across repeated emissions. Whole-compiler
peak memory also depends on the source and earlier compiler stages.

## Apple Silicon instruction rewriting

The forward pass consumes the current record before overwriting a slot.
It produces at most one record per input and looks ahead only in the
unread suffix. Three fields of the preceding original record survive
separately. These invariants keep the write cursor at or behind the read
cursor, so optimization needs just one instruction buffer. Register
liveness and known-value sets each use a bit for every register. The
encoder reserves a complete word before a four-byte append, retaining
the byte path for a boundary crossing.

A paired M5 run used the same self-host source at `1c18231`. The
candidate was built from that tree with only these backend changes.
Each compiler built `selfhost/native/znc.syl` for `macos-arm64` from
the unchanged source snapshot. The search path was empty. Both used
`--no-zagd --no-analyze --no-foreground-cache --archimedes-report`.
The order alternated for [seven pairs](../benchmarks/apple-silicon-2027/arm64-rewrites.tsv).

| Median | Earlier | Candidate |
| --- | ---: | ---: |
| Whole build | 5.50 s | 5.33 s |
| Rewrites | 548 ms | 414 ms |
| Encoding | 471 ms | 348 ms |
| Peak resident bytes | 576,045,056 | 488,800,256 |
| Retired instructions | 105.43 billion | 100.90 billion |

The candidate finished sooner in seven of seven pairs. All 14 outputs
matched the original compiler byte for byte. Their SHA-256 digest is
`620f6f9f5134e7ddd4517daaeaead3fa257d514da93ea2a31194ff342d314423`.
The candidate compiler's digest is
`1b74de5ec4ededa46522357f3726a0c9b317502ccf1d6ec1124131c72c4e3a2f`.
These are development measurements on a shared machine.

## Reuse fixed type layouts during native preparation

After generic instantiation, each lowering has an immutable declaration
order and one target layout. For at least 1,024 declarations the
Apple Silicon backend keeps computed record and union sizes by declaration
position. It retains the known prefix of each record's field offsets.
A query extends the prefix only as far as necessary. The next lowering
starts with empty tables. Smaller applications skip these tables.

The shared frontend reuses unchanged pointer spellings. Computing a
source origin now batches four byte updates before reduction. With a
starting residue below 1,000,000,007 and increments at most 256,
the intermediate is at most 1,000,000,007 × 257⁴ − 1.
This fits signed 64 bits. The origin test compares all subranges of
a mixed UTF-8 and CRLF input to the original byte loop.

On one Apple M5, the original compiler (`61f01acf181b7aa3`) and an
isolated candidate (`397dbd456e9eff74`) built the same `d031854` source
with the flags above. All 14 images matched the original compiler.
Six of seven pairs improved, with a median paired saving of 0.17 seconds.
The [raw timings](../benchmarks/apple-silicon-2027/arm64-layout.tsv)
also include nine pairs compiling a program that prints 42. Its outputs
matched and both wall medians were 0.01 seconds.

| Full build median | Earlier | Candidate |
| --- | ---: | ---: |
| Wall time | 5.08 s | 4.89 s |
| Body lowering | 711 ms | 579 ms |
| Peak resident bytes | 489,472,000 | 471,498,752 |
| Retired instructions | 101,172,459,531 | 98,053,368,677 |

## Frontend allocation lifetimes on Apple Silicon

On the executable build path, the driver releases the source-origin
record array after frontend checks and evidence capture. Machine lowering
and debug information still use the original declarations and source
buffers. Effect analysis releases temporary maps, bindings and traversal
stacks after the last read. Generic lookup keeps retained names alive and
discards temporary names and type descriptor arrays. The generic name test
measured 372,736 bytes retained across 4,096 lookups before the change and
zero afterward.

In seven alternating pairs on an Apple M5, both compilers built the frozen
`30fd292` source with the daemon and foreground cache disabled and an
empty executable search path. All 14 outputs matched the pinned compiler.
The [individual samples](../benchmarks/apple-silicon-2027/arm64-front-lifetimes.tsv)
identify the earlier compiler as `d2e77285afa87234` and the candidate as
`9821bd81ab4e29ae`.

| Median | Earlier | Candidate |
| --- | ---: | ---: |
| Full build resident peak in bytes | 478,298,112 | 418,447,360 |
| Full build instructions retired | 98,983,504,872 | 98,775,134,877 |
| Full build seconds | 4.90 | 4.91 |
| Tiny program resident peak in bytes | 5,963,776 | 5,980,160 |
| Tiny program instructions retired | 248,442,040 | 248,375,560 |
| Tiny program build seconds | 0.01 | 0.01 |

Full-build peaks were stable within each group, a 12.5% reduction. The
tiny program used one extra 16 KiB page. All nine tiny pairs produced
identical artifacts and output. Other work could overlap these timings.
The measurements support a memory saving on the compiler workload.
