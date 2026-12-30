# Ordered floating-point maps on Apple Silicon

The native backend recognizes small pointwise floating-point updates in
edition-2027 macOS ARM64 projects under Archimedes balanced and performance
modes. One iteration writes one element. The source expression can have two
to four leaves connected by `+`, `-`, and `*`. Leaves are indexed elements
or invariant scalar locals of the same precision.

```syl
fn apply(values: @borrows_mut []f32, increments: @borrows []f32, gain: f32) void {
    let i: i64 = 0;
    while (i < values.len) {
        values[i] = values[i] + increments[i] * gain;
        i = i + 1;
    }
}
```

The [complete example](../examples/ordered_slice_map.syl) prints `5`
when compiled in an edition-2027 project.

A fixed offset on each slice stream also supports small neighboring-element
filters. This loop smooths the interior of an audio sample block:

```syl
fn smooth(output: @borrows_mut []f32, samples: @borrows []f32, gain: f32) void {
    let end: i64 = samples.len - 1;
    let i: i64 = 1;
    while (i < end) {
        output[i] = (samples[i - 1] + samples[i] + samples[i + 1]) * gain;
        i = i + 1;
    }
}
```

The [smoothing example](../examples/ordered_slice_stencil.syl) keeps the
endpoint samples outside the update and prints `3` for its center output.

The [local buffer filter](../examples/local_slice_filter.syl) allocates
both slices inside the compute function. It initializes the samples,
schedules a smoothing pass and a blend pass, and checks every output
before printing the checksum. With nine input samples it prints `-441`.

NEON evaluates four `f32` or two `f64` elements per full group. The gain
is broadcast when its tree position permits. The two-input multiply/add
and multiply/subtract examples use seven instructions per full group
including the two loads, store, counter, and branch. Each arithmetic
operation retains its original precision, grouping, and operand order.
The code uses separate multiply and add or subtract instructions.

## Entry conditions and fallbacks

The loop has a private, uncapped induction local and a representable
invariant end. The frame scan rejects address exposure and enclosing loops.
The streams are either all raw `*f32` or `*f64` pointers, or all
`[]f32` or `[]f64` slices. Slices can be parameters, inline locals
allocated directly with `zalloc`, or a mixture of the two. Invariant locals must have the exact
element type. A slice subscript uses the induction variable or that
variable plus or minus a literal integer from 0 through 255. A map's
end can be a supported invariant integer or a
numeric slice's `.len` with an `i64` induction variable.
An access with a positive offset to the very slice supplying `.len`,
variable offsets, slice constructions that materialize a frame address, mixed pointer and
slice streams, mixed widths, calls, pending cleanups, and other
statement shapes keep ordinary lowering. Checked, memory-sanitized,
debug, hot, and edition-2026 builds also keep ordinary lowering.

The entry test is signed and executes before any element load or store.
The unsigned runtime count is the end minus the start. A displaced
`i32` subscript is guarded before computing byte addresses. If any
executed subscript can wrap, the compiler runs the original scalar loop.
Complete groups determine the vector trip count. The ordered scalar tail
accesses exactly the elements left over.

For a nonempty slice map, the common guards prove `start + offset >= 0`
and that `end - 1 + offset` fits in the signed induction width for each
stream. The length tests prove `end - 1 + offset < length`. These two
endpoints cover every intervening iteration, including the scalar tail.
The start guard conservatively uses zero when every offset is positive.
The dependence guard uses each stream's start address after applying its
offset. Each by-value parameter has a caller-copied descriptor. An
inline local keeps those same data and length words in its frame slots.
Direct descriptor reads leave the addresses of the locals unexposed.
The private-frame scan still rejects actual address taking and loops
inside another loop. The loop only writes numeric elements, so ordinary
well-typed storage keeps those descriptors stable.
If a bounds proof fails, execution starts the original loop
with the original induction value. Any writes before its first bounds
panic still occur in source order. Slice loops with no full group also
use the original loop.

Within a group, the vector loads happen before its store. For a read from
lane `b` to need the result of an earlier store from lane `a < b`, their
byte addresses must coincide. Let `e` be the element width and let `D`
and `S` be the start-adjusted destination and source addresses. Equality
requires `D-S = (b-a)e+v-u` for byte offsets `u,v` in `[0,e)`. Since a
group occupies 16 bytes, the distance must be 1 through 15. The guard
rejects those residues modulo 4096 for every source stream. Matching low
page offsets make the guard conservative for address tags and multiple
mappings of the same memory. The guard supports in-place updates and
backward or forward overlaps when a full group can preserve their ordering.
Each group's store happens before the next group's loads.

Slice maps use the original loop when this dependence guard rejects a
stream, including distinct slice descriptors that alias. The vector
loop requires zero FPCR. Other control modes also use the original
slice loop. Raw-pointer maps use their ordered scalar widening,
arithmetic, and narrowing sequence for these fallbacks. Under zero FPCR,
binary32 scalar transport quiets signaling NaNs. The vector path quiets
a raw right input before arithmetic so a signaling right NaN has the same
priority as its scalar counterpart. Scalar invariant leaves are normalized
during broadcast. For other finite values right-input normalization by
multiplication by `+1` is exact. Binary64 needs no such transport
adjustment.

The proof assumes each executed in-bounds access is valid and addresses ordinary
nonvolatile memory. Racing mutation and device I/O are outside this proof.

## Verify and measure

To isolate the map transformation from arithmetic and executable format
changes, build a second compiler in a fresh directory with only the map
selector disabled.

```sh
export ZNC="$PWD/archimedes"
bash tools/build-comparison-compiler.sh ordered-map /tmp/sylor-map-before
BASE_ZNC=/tmp/sylor-map-before/archimedes bash tests/run_amap.sh
```

```sh
ZNC=/path/to/new/archimedes BASE_ZNC=/path/to/prior/archimedes \
    bash tests/run_amap.sh
```

The gate checks native instruction bodies and guarded branches, byte
identity for refused loops, all 14,245 guarded raw buffer comparisons,
12,288 pointwise slice comparisons and 12,288 shifted slice comparisons,
displaced index wrap, and policy exclusions. Shared file mappings verify
the exact stores completed before source and destination bounds panics,
including when different offsets access the same descriptor. Signed
32-bit and 64-bit displacement overflow cases also exercise the fallback.
The gate tests an explicitly
specialized generic function and a separately built dylib called by an
application. The dylib probes change FPCR with a small object emitted by
Sylor's own Mach-O writer. They check rounding and flushing, exact result
bits, and FPSR equality against an ordered scalar loop, then restore both
registers. No external assembler or linker is required.

Set `AMAP_TIMING=1` and supply both compilers to measure seven alternating
pairs after warmup. The executable workloads validate every output element
and the harness verifies their stdout against an integer oracle. The timing
cells are f32 and f64 in-place runs of 16,381 elements for 2,048 passes, a
three-element f32 tail for 131,072 passes, and a cold foreground build of
the workload. Two additional cells use regular slice parameters for
16,381 elements and 2,048 passes in each precision. Their executable checks
every output element against an exact integer formula and reports the
number of validated updates. Timings include process startup, validation, and output.
The two stencil timing cells run the three-point update over the same
number of valid indices and passes. They verify every written element
against an exact integer formula and check the non-updated boundaries.

`tests/run_amap_locals.sh` checks both precisions of the local filter,
including empty and short outputs, and decodes its two NEON bodies.
It also checks bounds failures, in-place dependence, mixed parameter
and local descriptors, address exposure, and pending cleanup. Set
`AMAP_TIMING=1` and `BASE_ZNC` to a compiler without local-slice maps
to time seven alternating pairs of complete filter processes. Each
process allocates, initializes, filters, validates, and frees its buffers.

On the Apple M5, the [first seven pairs](../benchmarks/apple-silicon-2027/ordered-map.tsv)
compared the compiler at `62c5466` with that same source and the ordered
map pass enabled. The table shows the medians.

| Workload | Prior wall time | Ordered map wall time | Prior retired instructions | Ordered map retired instructions |
| --- | ---: | ---: | ---: | ---: |
| f32 in place | 223 ms | 10 ms | 3,813,409,989 | 74,277,167 |
| f64 in place | 239 ms | 12 ms | 3,182,243,804 | 133,135,758 |
| Three-element f32 tail | 9 ms | 7 ms | 66,092,595 | 30,330,393 |
| Workload build | 37 ms | 30 ms | 350,129,718 | 348,585,901 |

The benchmark executable occupied 33,152 bytes in both builds. The
updated executable's text section was 340 bytes smaller. The compiler
image grew by 33,024 bytes and reproduced its own bytes on the second
bootstrap stage. The measurements describe these fixtures on this host.
Linux x86-64 and Linux AArch64 builds of the shape fixture produced
byte-identical executables with the previous and updated compiler.

We [repeated the comparison](../benchmarks/apple-silicon-2027/ordered-map-integrated.tsv)
after integrating native package launch and expanded exact decimals. This
run used `196f6c8` and its successor with the map pass, both in balanced
mode. The f32 run fell from 229 ms to 10 ms and f64 from 213 ms to 13 ms.
Median retired instructions fell from 3,814,292,127 to 74,302,468 for f32
and from 3,175,587,816 to 132,949,190 for f64. The three-element run
measured 9 ms and 7 ms. Median build time was 26 ms and 25 ms, and median
compiler peak residency rose by 65,536 bytes. These small differences
need more samples before drawing a conclusion about build cost.

All these medians compare versions of Sylor. The compiler image
identifiers below are the first 16 hexadecimal digits of each SHA-256.

| Pair set | Prior | Ordered map |
| --- | --- | --- |
| First | `e59866927a3cf49e` | `6789472e59ce92c6` |
| Integrated | `6d490bfd0aeebe1e` | `a7526a5e258f1a69` |

### Integrated slice check

A second [seven-pair run](../benchmarks/apple-silicon-2027/ordered-slices-integrated.tsv)
on the Apple M5 compared `31d34aa0a10d7583` and `5e3174818f5777f0` using
the same typed slice workload. The f32 median fell from 169 ms to 6 ms
and the f64 median from 179 ms to 9 ms. Median retired instructions fell
from 4,544,064,657 to 73,565,154 and from 3,872,353,885 to 131,519,374
respectively. Median peak residency was unchanged for each precision
(1,589,248 and 1,703,936 bytes). These results cover this loop and input
size. They do not establish a general performance advantage over other
languages.

### Smoothing and a complete application

The [seven-pair stencil run](../benchmarks/apple-silicon-2027/ordered-stencil.tsv)
compares `27cda9d8681273da` and `3a819e147c2174ae` on an Apple M5.
Across 2,048 passes over 16,381 outputs, the median f32 run fell from
268 to 7 ms. The f64 median fell from 260 to 9 ms. The reductions in
retired instructions were 6,458,570,367 to 109,333,659 and 5,284,005,675
to 167,674,689 respectively. Median peak memory was unchanged in both
precisions. The loops reuse a small block.

The [local filter](../examples/local_slice_filter.syl) also measures
allocation, initialization, filtering, blending, validation and release.
Each launch processes 4,194,307 inputs. The checked sum is −14,680,190.

| Median over seven pairs | f32 time | f64 time | f32 peak RSS | f64 peak RSS |
| --- | ---: | ---: | ---: | ---: |
| [Initial](../benchmarks/apple-silicon-2027/ordered-local.tsv) | 118 → 58 ms | 117 → 59 ms | 35,012,608 bytes | 68,567,040 bytes |
| [Integrated](../benchmarks/apple-silicon-2027/ordered-local-integrated.tsv) | 118 → 58 ms | 117 → 61 ms | 35,012,608 bytes | 68,567,040 bytes |

The initial comparison uses `3a819e147c2174ae` and `885e7e68848698d0`.
The integrated comparison uses `ec1932c799d39c00` and `bafdbbdc9b632277`.
Both compilers in each pair had the same median process peak RSS.
The integrated run retired 2,577,827,726 → 1,149,624,299 instructions
for f32 and 2,319,004,205 → 1,081,187,550 for f64. Use
`AMAP_TIMING=1 BASE_ZNC=... ZNC=... bash tests/run_amap_locals.sh`
to repeat the application comparison.
