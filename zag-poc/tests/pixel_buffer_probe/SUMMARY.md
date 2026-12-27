# Candidate: replace the effect loop with an exact affine summary

The previous benchmark's baseline performs all 12 stages for every
pixel. This manually expressed candidate changes what is computed:
for each initial (red, green) pair and one batch-wide round count, it
computes final red/green and a reusable transformation of blue and alpha.
It does not memoize output pixels, reorder pixels, or read ahead. It also
does not apply this proof to the final clamp and conditional division.

Write the blue state after k stages as
`M*blue_initial + A*alpha + C (mod 256)`. At k=0 the coefficients
are (1,0,0). Red and green do not depend on blue or alpha. With
`F = old_green + 7`, the next blue update is `F*blue - alpha + 131`,
giving new coefficients `M*F, A*F-1, C*F+131` (mod 256). Thus the same
table entry applies to every blue and alpha for a given initial red and
green. The final held stage observes the actual normalized bytes and
runs unchanged. This is a ring proof, not a regression fit. A compiler
must reject, absent a separate proof, nonlinear terms in blue/alpha,
feedback from those variables to keyed state, shifts/divides in the
summarized region, observable intermediate values, and unproven
aliasing or per-pixel round counts.

Build `summary.zag` with the same focused Zag source driver as
`pixels.zag` and build the matching C++ control from `pixels.cpp` with
`-DSUMMARIZED` in place of `-DPACKED`. Pass the resulting two binaries
after `ZAG_PREINLINE` in the command from README.md. The harness adds
eight full-key-sweep cases (all 65,536 pairs with varying blue/alpha),
312 total buffer-oracle cases per executable, malformed input refusal,
and 234 timed exact outputs. No native SIMD or ordinary CLI automation
is claimed for this candidate.

| Pixels | Zag replay | Zag summary | GCC same summary | GCC AVX2 replay |
| ---: | ---: | ---: | ---: | ---: |
| 16,391 | 2.62 ms | 6.38 ms | 4.11 ms | 1.93 ms |
| 262,147 | 16.63 ms | 13.82 ms | 6.95 ms | 3.21 ms |
| 1,048,579 | 64.74 ms | 40.99 ms | 15.40 ms | 7.08 ms |

These are whole-process medians on one pinned x86-64 CPU, 13 shuffled
rounds per size, 12 stages plus holdout. Setup/allocation, file I/O,
ordered output, and building all 327,680 table bytes are included.
The paired Zag speedups from the summary were 0.37×, 1.18×, and 1.64×;
the largest case was still 2.75× behind same-algorithm GCC and 6.11×
behind GCC's packed replay by median paired ratios. This candidate must
not replace the default across protected workloads: it loses every
small pair and still loses to the relevant optimized C++ baselines.

Two independent followups: proof-gated byte-packing for unchanged source,
and parameterized summary synthesis with an explicit setup/reuse cost
guard. A per-frame table rebuild is not the same claim as safely
reusing one summary across many frames. Neither is enabled by default.
