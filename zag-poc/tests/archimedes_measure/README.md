# Paired native Archimedes measurement

Run from the Sylor compiler directory on Apple Silicon macOS.

```sh
BASE_ZNC=/absolute/path/to/baseline \
ZNC=/absolute/path/to/candidate \
ARCHIMEDES_MODE=performance \
BUILD_RUNS=4 RUNTIME_RUNS=12 \
bash tests/run_archimedes_measure.sh /tmp/archimedes-performance
```

Supply two signed native ARM64 compiler executables and an unused results
directory whose parent exists. The runner copies the compilers, verifies the
copies and their hashes, then uses those copies for the campaign.
`ARCHIMEDES_MODE` accepts `default`, `performance`, or `balanced`. The default
passes no mode option. Explicit modes apply to the candidate. The baseline
uses its usual command line so an older compiler can participate.

| Workload | Measured work | Independent output check |
| --- | --- | --- |
| `loop_chain` | Repository benchmark with 50 million dependent masked multiply-add iterations | The shell computes the final state by composing and squaring affine maps modulo 2²⁴ |
| `buffer_reduction` | Allocate and initialize 16,384 numeric elements, then sum the buffer across 2,048 reduction passes | Arithmetic series for a 256-element period, scaled by periods and passes |
| `event_dispatch` | Branch and call for each of 20,971,520 events with a running signed balance | Arithmetic series for the net balance over the repeating event groups |
| `record_scan` | Read a 896 KiB file, then scan it 20 times for newlines and decimal digits | Counts and numeric field digit sums derived from the generated records |

Each build starts from an identical source snapshot in a fresh edition-2027
project directory, with the daemon and foreground artifact cache disabled.
Preparation, hashing, and signature checks happen outside the measured build.
The OS page cache stays under normal host control. Repeated builds for each
compiler must produce byte-identical native images.

Runtime uses one warm-up pair excluded from the sample table. Subsequent pairs
alternate first position, and successive workloads start in reverse order.
Each run starts a fresh process in the same working directory with the same
arguments and inputs. It must exit successfully, print the expected bytes,
and produce empty stderr. Timed commands get an empty search path and a fixed
locale.

The results directory appears after the full campaign succeeds. It contains

- `measurements.tsv` with per-run order, mode, wall time, user and system CPU
  time, Darwin maximum resident set size in bytes, and exact binary size and
  SHA-256.
- `summary.tsv` with sample counts, minima, medians, and maxima by phase and
  compiler.
- `metadata.txt` with host details, compiler version banners and hashes,
  workload and input hashes, recorded arguments, and measurement settings.

macOS `time -lp` reports times in 0.01-second increments. A median can fall
between two reported values. Interpret times close to the timer resolution
accordingly. Runtime includes executable launch, file loading when applicable,
and witness output. The measurements describe these inputs on the recorded
host. A run with both paths set to the same compiler verifies the harness and
provides an order/noise control. `BUILD_RUNS=1 RUNTIME_RUNS=1` is enough to
smoke-test correctness, and multiple samples per compiler are needed for any
comparison of distributions.
