# Embedded posit and quire runtime

The compiler embeds `selfhost/native/numeric_rt.syl` while building
itself. When a program uses posits or a quire, the native backends parse
the same prefix of the embedded bytes in the original declaration order.
The saturating, fixed-point and residue-number paths keep their existing
gates and source loaders.

Edit the posit and quire implementation in `numeric_rt.syl`. Both sets
of declarations precede the ASCII `numeric-runtime: sat-fixed-and-rns`
partition line. The other numeric declarations follow it. A missing
or repeated boundary produces a compiler diagnostic when loading the
posit runtime.

## Bootstrap and offline use

Keep `numeric_rt.syl` beside `ncodegen.syl` in a bootstrap source tree.
The compiler that builds that tree needs `#embed` support for a path
relative to an imported source file. Both the current and historical
macOS seeds passed a separate probe that returned four exact embedded
bytes, including NUL and 255, after the original source directory moved.
An installed compiler has the runtime bytes in its image. Its working
directory and installed file layout do not need to include the source.

The old implementation reconstructed 23,511 bytes from 627
concatenations whenever the runtime was selected. Removing comments,
blank lines, and trailing whitespace from the selected embedded sections
reproduced all 23,511 bytes in order. The new compiler stores the complete
source file once, including comments and the intervening sections. This
replaces the generated instructions and allocation work for the
concatenations with a borrowed slice of static data.

## Reproduce the comparison

Use an Apple Silicon Mac and place the pre-change and rebuilt native
compilers in local paths.

```sh
BASE_ZNC=/path/to/old/archimedes ZNC=/path/to/new/archimedes \
    bash tests/run_numeric_runtime_embed.sh
```

The test copies just the two compiler images, builds five programs in an
isolated project, compares output images byte for byte, and checks native
stdout against expected answers. The fixtures exercise all posit widths,
quire cancellation, ordinary non-posit arithmetic, and mixed
posit/saturating/residue arithmetic. Linux x86-64 and AArch64 are
cross-emission checks. The native execution checks run on macOS ARM64.

For the compiler build comparison, build the baseline and updated
source trees with the same native seed, target, and flags. Run from each
tree's root so relative embed paths are resolved from the same layout.

```sh
/usr/bin/time -lp ./seed selfhost/native/znc.syl --target macos-arm64 \
    --no-zagd --no-zagd-profile --no-foreground-cache --no-analyze \
    -o ./archimedes
```

The comparison holds the source trees and seed fixed across three pairs,
alternates which tree builds first, and leaves the host filesystem cache
under normal system control. Report elapsed time and executable bytes
for each build. The measurements describe this workload on the tested
machine.

An edition-2027 strict check of the full compiler source removed all
1,254 diagnostics attributed to the former posit source builder. The
replacement has no diagnostics in that check. The full strict compiler
check still reports diagnostics elsewhere.

On the measured Apple Silicon host, the compiler image went from
12,070,400 to 11,575,040 bytes across the three pairs. Median clean
self-build wall time was 6.05 seconds before the change and 6.06 seconds
with the embed.

Seven pairs compiling the native `posit_multi.syl` fixture with the
same cache controls had 0.04-second median wall times in both cases.
Median peak resident bytes were 21,446,656 before and 10,715,136 with
the embed. Median instructions retired were 617,119,119 before and
568,829,138 with the embed. These measurements include compilation
process startup and writing the native image.
