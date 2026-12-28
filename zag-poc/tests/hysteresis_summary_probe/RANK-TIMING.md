# Rank timing: the smaller representation does not win by default

Replay, the per-token tree, and prefix blocks each produce the same final
state, event count, and kth event position. The native timing harness
emits one representation per binary. The corresponding C++ control uses
the same width, rows, update-skip rule, packed values, tree descent and
six-step population-count rank selection. Replay fuses count, state and
position in one pass. Build-time table admission is **not** timed; Zag's
kernel source is from the same prototype used by the residual generator.
This is code emitted by the checked-in ordinary CLI with no backend patch,
not an automatic Freedom win or a rebuild of HEAD.

    python3 tests/hysteresis_summary_probe/rank_bench.py --cpu 1 --with-zag-native --csv /tmp/rank.csv
    python3 tests/hysteresis_summary_probe/rank_bench.py --cpu 1 --cpp-arch x86-64 --csv /tmp/rank-generic.csv

Xeon Platinum 8573C, pinned logical CPU 1; GCC 14.2 at `-O3`, native or
baseline x86-64, and Zag seed SHA-256
`498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef`.
Two warmups and 13 randomized, paired rounds per case; 8,192 operations per
trace, with ranks including first, middle, last and absent. Both the
literal span framing table and a separately seeded all-16-row holdout ran
on the same protected regimes. All query results, including positions,
were checked outside the timed region against sequential oracles. The CSV
separates allocation/initialization from the combined edits and queries.
Process launch, I/O and validation are excluded. Mixed traces do not attempt
per-operation timer calls; edit-burst and query-heavy timing vary that mix
without instrumenting each operation.

| Framing workload | Default Zag replay / tree / blocks (ms) | GCC native replay / tree / blocks (ms) |
| --- | ---: | ---: |
| Read-heavy | 58.38 / 0.568 / 0.652 | 8.574 / 0.130 / 0.094 |
| Mixed | 34.16 / 1.129 / 1.605 | 7.986 / 0.230 / 0.156 |
| Edit burst | 0.203 / 1.923 / 2.184 | 0.076 / 0.363 / 0.186 |
| Dense ranks | 62.12 / 0.542 / 0.640 | 9.660 / 0.122 / 0.085 |

Aggregate setup plus work medians. In mixed framing, the same block
representation beats the tree **1.46× in GCC**, but loses by **1.38× in
default Zag** (both 13/13 paired). The holdout agreed on direction, 1.36×
better in GCC and 1.27× worse in default Zag (respectively 10/13 and
11/13). Replay wins both edit bursts even against the best C++ index.
No candidate should replace replay by default on these data. The smaller
representation remains a viable idea because the same method beats the
tree in native-target C++, not because Zag beat any C++ implementation.

Disassembly of the emitted Zag block executable shows no POPCNT by default
and three sites with explicit `--cpu=native`; current x86 lowering uses a
one-bit-at-a-time software count in the generic path. Host-native GCC
emits POPCNT; baseline x86-64 GCC uses its software-count helper (observed
calls to `__popcountdi2`). Turning on the host profile made Zag's mixed
blocks 1.76× faster (13/13; 0.912 ms median), but matching native-tuned
C++ blocks still led **5.52×** paired. The mixed holdout showed 1.77×
Zag host-profile improvement and a 6.11× remaining same-method gap.
The framing Zag tree executable is byte-identical with and without host
targeting. These control observations isolate a credible count-lowering
cost, not a complete causal attribution for the block gap.

Baseline-vs-baseline evidence is in `rank-generic-paired.csv`: mixed
framing blocks took 1.567 ms Zag versus 0.206 ms C++ and mixed holdout
1.895 versus 0.274 ms. The compiler gap therefore isn't just one side
using optional host instructions. An exact bounded-word software
count or a lower-count selection algorithm are concrete follow-on
controls. Any promotion needs the same semantic tests, a held-out target
and preservation of edit-burst performance.
