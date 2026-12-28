# Bounded baseline popcount: one-variable compiler experiment

The ranked-block experiment identified the generic Zag x86 one-bit loop
as a cost. This trial changes only x86 population-count software lowering,
not the application, state summary or CPU permission. The candidate
`swar-backend.patch` is an experimental patch, **not** a default backend
change. Both drivers are built from the same repository state and the
same checked-in seed, with exactly this patch applied on the candidate.
The focused driver goes through real source parse, native lowering,
register allocation, peephole optimization, x86 encoding and ELF emission.
It is not a rebuilt ordinary CLI or a full bootstrap.

The candidate uses 19 straight-line instructions: adjacent bits contribute
to 2-bit lanes; adjacent lanes sum into 4-bit lanes and then byte lanes.
Each byte is at most 8. Multiplication by repeated byte 1 sums the byte
counts into the high byte modulo 2^64. The total is at most 64, so there
is no byte carry. Full-width masks are loaded into registers. No optional
POPCNT, table read, extra ABI library dependency, or extra register save
is needed. The optional instruction path is unchanged. The measured
focused path exercises generic lowering, not CPUID cache dispatch.

Build the focused driver from a clean checkout, and from an otherwise
identical second checkout with the patch:

    ./znc --no-analyze --no-foreground-cache --no-zagd selfhost/native/peephole_source_probe.zag -o /tmp/count-base
    git -C .. apply --unidiff-zero zag-poc/tests/word_count_probe/swar-backend.patch
    ./znc --no-analyze --no-foreground-cache --no-zagd selfhost/native/peephole_source_probe.zag -o /tmp/count-new

Benchmark from the repo root on Linux x86-64:

    python3 tests/word_count_probe/check.py /tmp/count-base /tmp/count-new --cpu 1 --csv /tmp/occupancy.csv
    python3 tests/hysteresis_summary_probe/rank_bench.py --cpu 1 --cpp-arch x86-64 --focused-baseline /tmp/count-base --focused-candidate /tmp/count-new --csv /tmp/rank.csv

The occupancy probe checks every output against independent Python
bit counts, including 65,536 shifted 16-bit words, random words, each
singleton bit and complement, plus dense, sparse, zero-only and low-
singleton regimes. Its timed loop excludes initial input and final output.
The separate rank test retains two tables, four workloads, exact independent
rank checks and same-method C++ controls.

## Verified result and decision

Xeon 8573C, CPU 1, two warmups and 13 interleaved pairs. Each occupancy
variant matched 1,130,692 expected values per complete pass over the
five inputs. Driver SHA-256 prefixes were `90016f3f` (baseline) and
`e7cf07c0` (candidate). Rank replay and the per-token tree produce exactly
the same ELF bytes before and after, for both tables. Ranked-block binaries
changed, and independently checked outputs remained exact for every run.

| Occupancy input | Old / candidate median (ms) | Paired old ÷ candidate |
| --- | ---: | ---: |
| Edge and random words | 4.390 / 0.211 | 20.39× |
| Sparse with varied bit positions | 2.612 / 0.731 | 3.63× |
| Dense | 21.177 / 0.715 | 29.76× |
| Zero only | 0.465 / 0.729 | 0.64× |
| Low singleton only | 0.581 / 0.718 | 0.82× |

This is a substantial causal backend fix for nontrivial words, but not a
qualified global replacement: zero-only latency regressed 57% by paired
median, and low-singleton latency 22%. The patch is retained as evidence;
production lowering is unchanged. A hybrid fast return for 0 and 1,
or selecting the bounded sequence only under an independently checked
usage profile, must be benchmarked before promotion.

Mixed framing blocks improved 1.69×, from 1.143 to 0.679 ms, and mixed
holdout blocks improved 1.85×, from 1.522 to 0.821 ms. Candidate blocks
beat the matching focused baseline in all 13 pairs of all eight rank
cases. Generic optimized C++ still took just 0.203 ms and 0.218 ms on the
respective mixed cases, with the exact same block algorithm. Plain replay
still wins both edit-burst regimes. No ordinary CLI, full compiler
build or hardware-dispatch path was validated by this focused run.
