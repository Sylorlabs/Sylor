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
