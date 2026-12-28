# Keep the two Jacobi carry values out of the frame

The guarded sliding window removed two grid reads but added four net
frame references per cell. This exact native shadow tests keeping
the left and center values in XMM across the backedge instead.

The script accepts only three complete pinned executable hashes
and the exact 933-byte leaf from [the guarded experiment](SYLOR-SLIDING-WINDOW.md).
It checks the old instructions and local branches. Reassembly with
the substitution disabled must reproduce every original byte.
With substitution enabled, XMM8=center and XMM9=left at the row
header; XMM10 receives the eight-byte right load at its original
address. After the original output store, left receives old center
and center receives right. The two carried values are reset every
row. The neighbor-sum spill, arithmetic order, guard and replay,
all calling code, and the original entry address remain unchanged.
Internal branch displacements are relocated; padding follows RET.
These registers are caller-saved on Linux SysV. No general allocator,
compiler integration, new ABI, or broader ownership proof.

| Successful backedge | Frame-backed rolling | Register-backed rolling |
| --- | ---: | ---: |
| Static instructions | 66 | 60 |
| Explicit frame references | 24 | 16 |
| GPR/XMM MOVQ | 10 | 7 |
| Grid reads | 3 | 3 |
| Push/pop | 6 | 6 |
| Scalar adds / multiplies | 4 / 2 | 4 / 2 |

The unpadded leaf is 881 bytes instead of 933. The ELF does not shrink.
These are static counts, not retired events.

## Verify and reproduce

Use the previous trial's three exact binaries: window-region-perf,
window-region-grid, controls-region. Pass each as the first argument
to sylor_carry_shadow.py and produce carry-perf, carry-grid and
carry-controls, respectively. Run carry-controls (exit 0); run
sylor_carry_abi.py WINDOW/window-region-perf CARRY/carry-perf; then
sylor_carry_trial.py WINDOW CARRY --cpu 1 --csv RUN.csv.

The patched control passed all 504 guarded backing checks, 10
numeric guard cases and the in-place mutant. Five changed input
binaries were refused without emitting anything. The paired leaf
harness passed 384 bit-level comparisons (including all four rounding
modes, FTZ/DAZ, signed zero, subnormals and NaNs), comparing the output,
source, halo, six SysV preserved GPRs, and final sticky MXCSR flags.
SSE exceptions were masked. The harness poisons XMM8–10 before each
invocation and independently initializes source/destination arrays.
100 independent complete grids matched in five executable forms (500
comparisons). Timed cases use matching printed checksums; full-grid
oracles separately validate every cell.

## Result

Xeon 8573C CPU 1, 20 balanced five-way blocks per shape. End-to-end
timings include startup, setup, guard, every sweep, and output.
Ratios are medians of paired ratios.

| Shape | Carry vs frame-backed window | Carry vs prior cursor | Same-plan scalar C++ lead | Optimized cursor C++ lead |
| --- | ---: | ---: | ---: | ---: |
| 3×1024×401 | 1.061× (15/20) | 1.088× | 1.464× | 1.507× |
| 256×256×200 | 1.145× (17/20) | 1.073× | 2.543× | 5.979× |
| 263×257×257 | 1.189× (20/20) | 1.145× | 2.736× | 6.136× |
| 679×511×31, seeded | 1.155× (19/20) | 1.088× | 2.829× | 3.948× |

[Raw timing pairs](sylor-carry-paired.csv). Register ownership across
the edge changes the outcome of the same three-read plan. It does
not close the optimized C++ gap, establish a protected floor, or
verify a full self-build. Candidate integration must represent typed
loop values, their entering and latch definitions and available
registers, and separately verify memory leases and unknown/exit
edges. No default changed.
