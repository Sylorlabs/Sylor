# Optimized C17 versus C++20: one real full-grid stencil

This is the same mathematical recurrence and signed qword storage as the
archived ordinary Sylor full-grid workload: logical u16 values, immutable
zero outer cells, two private disjoint ping-pong buffers, and a snapshot
after the last swap. Input samples and all intermediate sums fit the
declared types. Both builds use the same common C/C++ source; the only
intentional build changes are C vs C++ compilation mode, standard flag
and the corresponding GCC driver. No manually disabled inlining, forced
vector intrinsics or different alias contract. This isolates compilation
mode, not all possible C or C++ program designs.

## Exact result

GCC and G++ 14.2.0 on an Intel Xeon Platinum 8573C with
**-O3 -march=native -flto** emitted **identical linked .text**: 2,779 bytes,
SHA256 **65a5c9e01d2f8effcda69635fc36ddee8b3d644726628e70d1521f762b3dc3da**.
The naturally inlined bulk update computes eight cells' arithmetic in
parallel; both use the same signed rounding correction and arithmetic
shift for the vector division by eight. Both also contain the same
hardware division in a scalar remainder at 0x1931, so neither eliminates
division everywhere. This is observed emitted code, not retired-instruction
counts. There was no timing.

The files are not identical. On this glibc, the CLI imports strtol in C17
and its __isoc23_strtol alias in C++20, requiring GLIBC_2.38 for the latter.
Each binary's only DT_NEEDED library is libc.so.6. The numeric arguments
are checked base-10 inputs; this linkage difference is not stencil work.
Code identity does not by itself guarantee identical whole-process timing.

108 native executions matched the independent Python oracle: 6 exact archive
input hashes and prior query answers per language, 44 full-grid checks per
language (varied shapes including vector-width boundaries and zero steps),
and 4 rejection checks per language. The original broader benchmark also
timed setup and other modes. Its Sylor and old C++ timing results are not
reinterpreted as timings for either of these binaries. This shows no
intrinsic C-vs-C++ hot-loop advantage on this example.

## Reproduce from this directory

~~~sh
python3 -B probe.py ../native_observed_stencil_probe "$NEW_EXTERNAL_WORK" --cpu 2 > replay.json
cmp evidence.json replay.json
~~~

The input may instead be an exact copy of that existing archive. Recreate
instruction addresses/hashes on the same GCC, binutils, glibc and host ISA;
a different host may emit different instructions in both builds.
The new external directory contains the programs, extracted text and
disassembly. None of those generated binaries is included.
