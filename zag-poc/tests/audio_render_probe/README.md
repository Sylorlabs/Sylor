Run: `bash reproduce.sh ../../znc 2` from this directory or pass a
compiler and an allowed CPU. Source is the repo's Zenith-derived
`examples/audio_render.zag`, not a real-time DAW integration. Exact
bytes before its example main (including gain/renderBlock) are copied
into the native benchmark. Audited source SHA-256
8971bf3124ba805619b028a7e1dd8dc95e09697ead4d6d07179774428bad4dc4;
stock seed SHA-256
498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef.
Source checkout HEAD was 8db944785233a224ec6b94c6693a8cca3d62ec7f;
only the seed, not the evolving selfhost sources, builds this artifact.

Original render starts at phase 0 each time. 33 blocks at distinct
frequencies (73+37*j) and varying lengths produce distinct phase
trajectories without altering it. Jagged lengths, buffer storage and
all 540,507 full output samples are checked via Python binary64 and
libm. This seed carries this f32 as binary64, and sinf lowers to x87
FSIN. Strict C++ compares double with equivalent x87 and with double
libm, not separately narrowed true f32. GCC -O3 -march=native, no fast-math or FMA contraction.

CPU2, three warmups, 11 shuffled paired runs, wall-milliseconds,
startup and write syscalls to /dev/null included. Full oracle is
outside timing. Zag 33.091, C++ same-FSIN 28.825, C++ libm 10.038 ms.
Paired ratios 1.152x and 3.290x in C++'s favor. Native code inspection:
Zag spills phase/sine/arguments to RBP slots and calls gain per
sample; C++ x87 uses x87 stack dataflow and inlined gain. This does
not isolate which contributor dominates or measure callback jitter.

The timer captures the child's stderr while sending binary output to
/dev/null. Earlier samples used timeout polling with no captured pipes,
which quantized measurement and are discarded. The unedited ordinary
build warns about a decreasing loop in the harness, though both actual
counters increment, execution terminates, and the full length matches
the oracle. This is the repository seed's ordinary CLI, not the
experimental rebuilt CLI. The x87 match isolates a closer comparison;
the libm row measures a different sine implementation and is not a
same-instruction codegen claim.

## Isolate the retained gain call

A second pinned set adds a fourth build: otherwise matching strict
C++ x87, but keep `gain` out of line and disable interprocedural analysis
for the helper. Build and run all four with the same script. No
timed inputs or oracle changed. All four matched all 540,507 samples.

| Build | Median |
| --- | ---: |
| Zag seed | 33.40 ms |
| C++ matched x87, inlined gain | 29.11 ms |
| C++ matched x87, retained gain call | 30.46 ms |
| C++ libm | 9.94 ms |

Relative to the Zag seed, paired gaps were 1.157×, 1.089× and
3.342× respectively. Retaining the gain call explains some of the
same-instruction gap (and can affect register allocation as well as
call overhead), but not all of it. Switching the sine implementation
is the much larger difference for this workload. Neither optimized
C++ uses fast-math; libm changes the numerical implementation and must
retain error checks for any proposed replacement. Both runs pinned
CPU2 and measured process throughput, not a real-time latency claim.
