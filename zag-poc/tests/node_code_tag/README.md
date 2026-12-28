# Sylor parser: match the AST tag without snapshotting its unused payload

Binds one expression switch in compiler-owned `node_code` to the exact
pinned `b287e04fe118595f577f877fae29f70bb87a8133` AST and trusted loaded
source graph. The pointer access and evaluation path stays once-only. The
same distinct 26 stable code literals are returned by the original native
tag ordering; break/continue still take the zero fallback. No arbitrary
pointer switches or normal compiler defaults are changed.

[The focused emitter and reproduction steps](driver/README.md) cover both
admission and refusal, not only a parser microbenchmark. The pinned focused
driver emitted base/tag for eight source inputs, 40 actual compile and
execution checks. All three exact trusted inputs admitted exactly one
site. Five controls refused and remained byte-identical to stock; both
base and counted-vs-plain outputs retain the required byte equality.
The optimized `node_code` body from the 28-tag fixture is byte-identical
to that same body in the actual emitted parser frontends. Before testing
the tag it now loads **one word and stores no payload** instead of reading
29 words and storing 28 payload words. Same fixed frame and callee saves;
the helper is 656 bytes smaller.

## Actual emitted parser comparison

The [separate independent oracle](oracle/README.md) verified byte-for-byte
ordered output and recomputed stable IDs/spans for **70,932 origin rows**
across seven runtime inputs, including qualified clones, in-place node-kind
rewrites, and an embedded resource. The timed executables are not the
instrumented trace builds. They read and parse actual compiler sources and
imports and print a constant-size witness; this includes fresh process
startup but not the build of the parser binary, typing/codegen, or self-hosting.

| Workload | Base median | Tag median | Paired wall reduction | Tag wins |
| --- | ---: | ---: | ---: | ---: |
| Compiler parser test | 651.95 ms | 555.79 ms | 14.74% | 19/20 |
| AArch64 encoder contract | 225.03 ms | 188.58 ms | 14.85% | 20/20 |
| x86 encoder test | 232.05 ms | 200.33 ms | 15.87% | 18/20 |
| AArch64 optimizer | 178.79 ms | 151.42 ms | 16.60% | 16/20 |

Twenty balanced fresh-process pairs per case on CPU 7. Ratios use paired
samples, not the two columns' independently computed medians.
The timings support a faster **emitted parser process** in this experiment.
They do not isolate how much comes from avoided copies: the shorter code
changes layout, and even the zero-call control differs by about 0.11 ms per
fresh process. Both order strata favor tag on the large workloads.
[Raw samples, exact witnesses, layout comparison and run settings](evidence/)
include the protected empty control. Displayed path labels are normalized
for portability; source hashes are unchanged and saved trace IDs/digests
were computed on the original paths. No global speed or full compiler claim.

Separately, [baseline CI evidence and the reorder-only patch](main-ci/README.md)
show that pinned main did self-host on Linux x86-64, while the 1 GiB gate and
release artifact remained unverified. That result does not apply to this
research overlay.

Follow-up: the [same-ELF copy-only control](../node_code_tag_same_elf/README.md)
held code placement, owner, startup and original binders constant. Skipping
only the unused payload copies did **not** reproduce the separate-image
gain. On the main parser case it tied (8/16; -0.012 ms paired median).
Do not attribute the 15–17% measured above to payload copying alone.
