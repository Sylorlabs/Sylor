# Bounded byte window for the real Sylor zlib inflater

**Result:** a portable way to do less work in literal-heavy input, not a safe unconditional default. This probe keeps input format, output, error codes, error offsets, and partial output unchanged on the tested domain. It does not change the compiler or the standard library in place.

Source pin: renamed-main snapshot `b287e04fe118595f577f877fae29f70bb87a8133`. `prepare.py` copies only needed files from that checkout to a scratch directory and replaces the per-bit loops in `std/zlib_inflate.syl`. A nonempty read has already checked its full logical extent; a peek clamps the live bits to the logical limit before zero-padding the high bits. Assemble **at most three guarded byte loads** for up to 16 live bits, shift by the low three position bits, then mask. A wider peek keeps the original loop. No load of a byte wholly outside the requested, logically live window; in particular, the trailer does not contribute high peek bits. Neither valid read with prior sticky error nor rejected read changes old error/position semantics. The existing library writer, Huffman tables, overlap copies, and Adler verification are unchanged.

## Reproduce

Build the focused source driver using the instructions in [SYLOR-SOURCE-ROUTES](../compiler_workload_probe/SYLOR-SOURCE-ROUTES.md). It is seed-built from the actual pinned Sylor source, not the checked-in CLI when running these probes. Driver ELF SHA-256 is `ce7fe6f1d1097fb9a0763c5cad91db2460dae6e7b528b1a92ab396375e7c17ca`. For both source arms, the driver must report `verified-ast-bridge` and `ast-subset`. This is source-derived standard-library research, not an installed CLI or bootstrap claim.

```sh
CPU=1 bash run.sh /path/to/clean-b287e04/zag-poc /path/to/source-driver /path/to/new-scratch
# append --verify-only for correctness without timings
```

Needs Python 3 with zlib, GCC C++20, zlib development headers/library, Linux taskset, and the pinned source and driver. Raw source `std/zlib_inflate.syl` SHA is `6d22e3a9275884d8f3497f1e5d5ab549170810326b40c9856c4b1dd7c04c43c0`; candidate `60dda6eaa89c41bd017315e4cd4357a536025a0ae159dea73a529ae0d4102551`. Existing upstream suite differs only in relative import spellings to use the scratch overlay. Rebuilt machine files and generated compressed inputs are not checked in. Input/output SHA and toolchain identity are given in `manifest.txt`; compressed input bytes can vary across Python/zlib compressor versions.

## Verified and timed

Both arms passed all 14 upstream tests and 537,240 **native** read/peek assertions per arm: 74 patterns (including 40 one-hot bit patterns), every cursor over five bytes through EOF + 1, all byte limits, read counts -1 through 17, and both sticky states. Five generated/replayed valid shapes compared complete output against Python zlib and independently ran the system libz control; 1,144 additional malformed or mutated cases matched the original end to end by actual partial bytes plus exact `(status, offset, len)`. All 13 status values were represented, and four still-valid mutations matched Python zlib bytes. Seeded terminal witness `78019b3071d2e42953010bf90370` decodes to `909192939495`; decoding its final symbol needs a 9-bit table peek with 7 live bits. An independent bounded model checked 188,160 value/position/error tuples (including non-byte limit cases), with 491,232 versus 140,896 modeled source-byte reads; these are **not** measured native loads or weighted by the workload.

First and only paired campaign: CPU 1 Intel Xeon Platinum 8573C, Linux, six blocks per shape (all six orders of base/window/libz, seeded randomized schedule), 90 native runs with full output checks afterward. Process wall time includes input read, repeated full decode, allocation and checksum, and writing one full resulting stream; elapsed time excludes verifying that result. The three largest classes and mixed stream decoded three times per process; short terminal decoded 12 times. The comparison program was built with GCC 14.2 `-O3 -march=native` and dynamically linked distro libz **1.3.1** (not rebuilt). It is a strong practical valid-input control; it accepts caller-provided output storage and is not a matching DEFLATE implementation or error-status oracle. No matched C++ bit-only kernel was timed. Python corpus generation/valid oracle was Python 3.12.16 with a separate zlib reporting 1.4.

| Shape | Base / window / libz median wall (ms) | Paired base ÷ window | Window faster | Paired window ÷ libz |
| --- | ---: | ---: | ---: | ---: |
| Literal-heavy dynamic | 59.701 / 32.217 / 8.867 | **1.735×** | 6/6 | 3.614× |
| Fixed, backreferences | 12.065 / 16.275 / 4.121 | 0.799× | 2/6 | 3.358× |
| Stored only | 10.269 / 9.084 / 3.686 | 1.091× | 4/6 | 2.448× |
| Mixed with sync blocks | 13.874 / 13.842 / 4.684 | 1.022× | 3/6 | 2.800× |
| Short terminal | 2.157 / 3.409 / 2.505 | 0.894× | 3/6 | 1.133× |

Ratios are medians of same-block ratios, not quotients of the marginal medians. Literal-heavy improved 6/6, but system libz still led. Fixed backreferences lost four of six pairs, stored lost two, and short-terminal is process-overhead dominated. A locked all-scenario floor therefore rules out defaulting to this rewrite. No post-hoc tuning or rerun followed the loss. `oracle.csv.gz` and `paired.csv` retain the full correctness and timing samples.
