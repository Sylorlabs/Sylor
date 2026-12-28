# Does the remaining staged ray-tracer gap come from the clipping call?

**No-go on this one callsite.** Replacing the staged Sylor call with the
same loop-local body recovered **0.365%** of the paired 32-frame gap
against optimized C++, below the predeclared **25%** gate. No default,
compiler pass, or production workload changed.

## Reproduce

Supply a new working directory outside the compiler source tree, a
`zag-poc` research checkout containing the committed
[axis slab probe](../axis_slab_probe/README.md), the existing focused
driver, and a CPU:

```sh
bash tests/axis_slab_residual/run.sh /tmp/sylor-axis-residual \
    /path/to/zag-poc /path/to/source-driver 1
```

Use the [source-route instructions](../compiler_workload_probe/SYLOR-SOURCE-ROUTES.md)
to rebuild that driver. Tested with source `b287e04fe118595f577f877fae29f70bb87a8133`
and driver SHA-256
`ce7fe6f1d1097fb9a0763c5cad91db2460dae6e7b528b1a92ab396375e7c17ca`.
The driver reported `verified-ast-bridge` / `ast-subset`; this is not
a full standard CLI rebuild. The optimized C++ reference is the
unchanged staged build with GCC 14.2.0 `-O3 -march=native`
`-ffp-contract=off -std=c++20`. The runner builds everything into its
explicit working directory and writes a fresh `paired.csv` there.
Append `--verify-only` to build and check without timing.
[Original pairs](paired.csv) record the campaign below.

## What changed and what stayed exact

The generator pins both staged Sylor source variants and changes one
callsite. The inline block still reads X, Y, Z in the same order,
clips against `best_t` inclusively, and leaves every helper definition,
table allocation/fill, sphere order, strict closer-hit condition,
and shading operation unchanged. Source inversion restores each input
byte-for-byte. Usual builds and separate untimed trace builds used the
same driver. All four historical whole-frame goldens matched across
four timed variants; original `--verify`, staged interval controls,
and zero-frame rejection passed. Untimed traces (same four variants)
matched 65,536 ray winner/distance/color tuples, SHA-256
`842bfacef6162be88cd15f96871e24e086b9a8e8cd09d632ec9be6b527cdfbb4`.

An independent static inspection found the original rendering call at
ELF file offset `0x4a89`, target `0x42c0`. The inline renderer has no
call to that target, though the helper definition remains. The three
eight-byte table loads still occur in X, Y, Z order (old offsets
`0x49a0/0x4a15/0x4a51`, new `0x49a0/0x4a15/0x4a54`), and the sphere
narrow-phase call remains. Static instructions in the original
post-argument caller range plus full helper were 146, versus 111 in
the inline clipping range; these count instructions present on all
paths, not instructions retired. Frame accesses in those ranges
were 39 vs 34. This is a source A/B; it changes lowering and allocation
near the callsite and does not measure an isolated CALL instruction.

## Decision

Xeon 8573C CPU 1; eight balanced serial four-way blocks per shape.
Wall time includes startup, allocation, complete table build and
render, checksum, and output. Parentheses denote inline wins over
the called staged Sylor.

| Frames | Original Sylor ms | Staged Sylor ms | Inline Sylor ms | Staged C++ ms | Paired call / inline | Staged C++ lead after inline |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 17.981 | 7.409 | 7.597 | 5.687 | 1.072× (6/8) | 1.320× |
| 32 | 618.932 | 231.967 | 233.379 | 59.421 | 1.003× (4/8) | 3.755× |

Absolute times are medians; ratios are paired medians. The
predeclared gap metric is the median per block of
`(staged Sylor − inline Sylor) / (staged Sylor − staged C++)` for
32 frames. All eight denominator values were positive. Its value
was 0.00365 (0.365%), not 0.25 (25%). Individual blocks varied
substantially; one-frame data are startup-sensitive and one block
had no positive gap, so that row was diagnostic only. This result
doesn't show such calls can never matter; it rejects this callsite
as a material remedy for the measured gap. The historical Sylor
and C++ geometry data layouts differ; their remaining ratio is
not an isolated compiler comparison.
