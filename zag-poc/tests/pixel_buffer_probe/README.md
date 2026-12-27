# Ordered pixel-buffer hold-out

This fixture is not the earlier scalar sum test. Its caller supplies
planar RGBA bytes from arbitrary files. The program produces a separate
buffer with each channel in the original pixel order and alpha unchanged.
The independent Python oracle compares **all bytes**, including alpha,
after each output, including timed samples. It checks 0–33 pixel lengths,
63/64/65/129, four effect counts, normal and held-out final stages, plus
malformed size rejection. Inputs and outputs do not overlap. This does
not establish semantics for an overlapping or strided API.

The held-out stage includes saturation and an unsigned high-bit decision.
The AVX2 comparison uses wrapping low-16 add/multiply only in the earlier
stages, where the sole observer is a low-8 mask. The held-out stage instead
uses explicit clamp and a high-bit test on the already-normalized byte
range. No stage is omitted or reordered. The last 0–15 pixels run through
the scalar code. The vector implementation is **C++**, not generated Zag.

Build the unchanged Zag source through the focused source driver at
8b181f6 (before inlining) and b8a80d6 (with inlining), passing `owned`.
Compile C++ with `g++ -O3 -march=native -static -Wall -Wextra -Werror`;
also compile with `-mavx2 -DPACKED` for the exact packed comparison, on
a CPU with AVX2. Reproduce using
`taskset -c 1 python3 run.py ZAG_INLINE CPP CPP_PACKED NEW_DIR ZAG_PREINLINE`.
The script captures the child pipes while timing instead of polling
`wait(timeout)`, which quantized early diagnostic runs at roughly 15.5
and 31.5 ms. Those runs are not used for reported times.

One x86-64 pinned run (13 shuffled rounds per size, static executables,
includes startup, file I/O, allocation, and ordered output):

| Input | Zag pre-inline | Zag inline | GCC -O3 | GCC AVX2 |
| --- | ---: | ---: | ---: | ---: |
| 262,147 pixels | 21.65 ms | 16.10 ms | 9.38 ms | 2.16 ms |
| 16,391 pixels | 2.11 ms | 2.47 ms | 2.15 ms | 1.37 ms |

At the larger size inline Zag won all 13 paired rounds against previous
Zag; GCC AVX2 was 7.15× faster by median paired ratio. At the smaller
size the inline A/B was roughly tied by median paired ratio (0.998×);
the small-size timings were variable, so this isn't a universal gain.
There were 304 exact oracle cases per variant and 104 matched timed
outputs. This is not a full renderer, native Zag SIMD, or release proof.
