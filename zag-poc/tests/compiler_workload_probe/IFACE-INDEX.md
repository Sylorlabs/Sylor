# Frozen interface counts in native x86 layout

This is the lean follow-up to [the instrumented trial](IFACE-COUNT.md).
Four x86 layout queries now read one per-lowering table instead of
constructing a name and scanning all declarations on each query. No
test flag or profiling dispatch is part of the candidate. The table is
built after generic expansion and before layout; an input with no
interface markers allocates no table backing storage. An exact byte
suffix, first-function-marker order (including zero methods), and
borrowed key lifetime preserve the parser's earlier lookup semantics.
The parser's method list/name/return APIs, other x86 count sites, and
other targets are unchanged.

## Reproduction

Build `selfhost/native/peephole_source_probe.zag` independently from the
baseline commit `4e6a739` and this candidate, using the checked-in
`znc --no-analyze --no-foreground-cache --no-zagd` for each checkout.
Run from the candidate checkout:

```sh
python tests/compiler_workload_probe/iface_index_trial.py \
  /absolute/baseline-driver /absolute/index-driver \
  --cpu 1 --pairs 4 --csv /absolute/paired.csv
```

The two source dependency trees and seed differ only in the two changed x86
files. Both use the driver's `owned` pipeline. Measurements cover the
entire focused process from input parse to ELF write, including index
construction and disposal. Runs are paired and order randomized after a
warmup. Runtime checks and the emitted compiler smoke are outside timing.

The generated holdout has 12 interfaces with one to four methods each
(enough for table growth), 120 wrappers, and 120 decoy declarations.
Every wrapper runs and every method is exercised; the oracle sums the
exact integer terms independently. Five existing native fixtures also
cover interface dispatch, mutation, and aggregate arguments. The emitted
parser/encoder compiles an additional source function to identical packed
bytes; all compared ELFs must be byte-identical.

This is source-built x86 compiler evidence, not a complete CLI
bootstrap, release gate, or comparison of generated-program speed.

## Results

Xeon Platinum 8573C, CPU 1. Four measured pairs per workload.

| Input | Baseline wall median | Index wall median | Paired wall reduction | Index wins | Peak RSS baseline → index |
| --- | ---: | ---: | ---: | ---: | ---: |
| Parser / encoder | 13.535 s | 9.611 s | 28.03% | 4/4 | 112.14 → 96.73 MiB |
| Pixel backend | 14.954 s | 10.438 s | 28.41% | 4/4 | 114.62 → 98.83 MiB |
| Interface holdout | 0.436 s | 0.367 s | 16.39% | 4/4 | 16.37 → 16.37 MiB |

All six native fixtures matched their runtime oracle and both ELF outputs.
Each pair's ELF bytes matched, as did the downstream parser/encoder smoke.
See [raw timings and ELF hashes](iface-index-paired.csv). Driver SHA-256s:
baseline `90016f3fb8c636f064d3ab40ca4d97b55c095bd6df9093b4f37165026ef1d0b0`;
index `15a828bac7290c9a628c7549be2d7d78d37a3e2c7c5c04803ee4ac450dc01508`.
