# Closed canonical CSV: warm transform and release

Research-only. The unchanged checked-in Linux Sylor seed at b287e04
builds both the ordinary materialized provider call and a manually selected
closed fused caller. No compiler default, standard provider, or bootstrap
changed. GCC 14.2 builds one control source as C17 and C++20 using
`-O3 -march=native -flto`. Both languages share the same GCC validator;
materialization uses a pooled decoded arena, not Sylor's per-cell tables.
The fused plans are algorithmically equivalent, not instruction-for-instruction:
GCC appends spans with memcpy and Sylor pushes bytes through an ArrayList.

On one pinned AMD EPYC 9V74 CPU (logical CPU 2), preload input outside
the clocks, execute the indicated untimed warm repetitions, then time
transform + status/length + full output digest + release. Report both thread
CPU and monotonic wall, not process startup or end-to-end file I/O. GCC
releases its intermediate table before digest; Sylor releases it after.
Both count the release and include it in the timed interval. Paired by
round, randomized role order, identical repeat counts within each fixture.
Eleven blocks per case, eight cases, fifteen roles, 1,320 receipts.
The independent oracle checked all receipts and 4,968 exact final-image
byte/status results outside timing, plus the selected fixtures' exact bytes.
The half-megabyte case requires just one timed transform per warmed process;
it is not sustained streaming. The empty/tiny timings are near overhead on
the GCC side and are not general throughput measurements.

For 558,888 mixed CSV bytes, per-process phase medians for one transform
were ~581 ms ordinary Sylor, ~15.88 ms fused Sylor, ~2.00 ms fused C17
and ~1.78 ms fused C++20. The medians of the paired ratios give a **35.0x**
Sylor fusion win and **8.91x** remaining C++ lead on the matched plan; all
11 pairs agree on each direction. The separate Sylor logical-allocation
image observed **100,028→15** calls with zero net live bytes in both.
This telemetry does not measure kernel calls, allocator time or RSS.
Timing in the late-malformed/cap fixtures is not valid-input throughput.
Valid workloads include counts where C17 vs C++20 changes order; neither
language always wins. Do not subtract digest-only measurements from the
full observed scope. The remaining fused gap has not been causally
allocated between per-byte append, digest, allocator and code generation.
The current comparison is evidence for work reduction, not a proof of a
general automatic transformer or a protected performance floor for rollout.

`paired.csv.gz` preserves all counter-free brackets.
`summary.json.gz` records exact inputs, image hashes, paired distributions,
and separate allocation effects. The 9th-order bound is one-sided per cell,
not a simultaneous multi-workload claim. `gcc-prior-parity.json` is the
prior 3,312-run exact oracle receipt for the standalone optimized controls;
`gcc-preflight.json` is the separate clock wrapper admission receipt.

Replay with `bash replay.sh /absolute/pinned/Sylor/zag-poc /new/work 2`.
Then `python3 -B alloc_probe.py /absolute/pinned/Sylor/zag-poc /new/alloc 2`
builds distinct observed-allocation ELF; pass timing CSV, allocation ELF,
Sylor timed ELF, GCC C17 ELF, GCC C++20 ELF to `summarize.py`.
Time values are machine-specific, not expected to replay byte-for-byte.
