# Early release of owned native instruction streams

The ordinary x86 compiler has a unique owner for the incoming peephole
buffer. The borrowed API must preserve the caller's original; that causes
three backing allocations to coexist during its first basic-block pass
(original, locally rewritten, basic-block output). Transfer the incoming
buffer only at the four owning call sites. Detach the source descriptor
before the first pass. Release its backing allocation immediately after
the first local pass completes. The local and basic-block rules, their
iteration order, and their fixed-point condition are unchanged.

The checked-in Linux x86-64 seed from #84 compiled the focused native
fixture. Exact instruction fields matched on 65 stream fixtures, the
borrowed input remained unchanged, and the consumed descriptor became
empty. A separate runnable ELF with control flow and stack accesses was
byte identical in the two modes and exited 42 in both.
A separately compiled mutant that bypassed the consuming fixpoint was
rejected by the differential test (exit 2).

Three fresh processes per mode and input shape, pinned to the same CPU,
showed identical counts/checksums and the following process peaks:

| Synthetic 1.5M-instruction shape | Borrowed | Consumed | Change |
| --- | ---: | ---: | ---: |
| No rewrites (1,500,000 survivors) | 211,192 KiB | 152,576 KiB | −27.8% |
| Rewrite-heavy (900,017 survivors) | 161,948 KiB | 124,416 KiB | −23.2% |

`paired.csv` records every fresh-process observation. This is an isolated
compiler pass, not a whole-compiler timing or memory claim, an application
speedup, or a successful release gate. The second full buffer is still
necessary for each out-of-place rule pass. Earlier AST allocations still
exist, and the end-to-end compiler memory effect must be measured rather
than inferred by adding reductions from isolated stages.

Reproduce on x86-64 Linux:
`taskset -c 1 bash tests/run_peephole_ownership.sh NEW_EVIDENCE_DIR`.
Set `ZAG_PROBE_SOURCE=1` to include the focused source-to-ELF comparison.

The focused driver subsequently compiled the unmodified repository
examples `audio_render`, `strings`, and `struct_basic` through native AST
lowering, register allocation, optimization, and both peephole ownership
paths. All three ELF pairs were byte identical and ran successfully.
The hashes are in `source-elf-sha256.txt`. This still is not a full
ordinary CLI rebuild or an enforced memory-gate run.
