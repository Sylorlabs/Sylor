# Apple Silicon results

These results describe one Apple M5 with 24 GiB of memory running macOS 26.6.2.
The paired campaigns used the clean Sylor revision `62c5466`. Archimedes
compiled the same edition-2027 workload sources on both sides. Its own
source project builds as edition 2026.

## Native builds and execution

The seed comparison pairs the pinned `znc 2026.07.0-dev` image at its default
policy with the pinned `Archimedes 2027.0.0-dev` image at balanced with math
off. Compiler revisions and policy selections both differ in this comparison.
The runner uses a fresh project for each native build with the daemon and
foreground cache disabled. Runtime includes process startup and captured
output. Each row has 20 alternating build pairs and 32 alternating runtime
pairs. All observations passed the independent output witnesses.

| Workload | Seed build median | Archimedes build median | Seed runtime median | Archimedes runtime median |
| --- | ---: | ---: | ---: | ---: |
| Loop chain | 44.0 ms | 16.5 ms | 514.5 ms | 31.0 ms |
| Buffer reduction | 63.5 ms | 24.5 ms | 247.5 ms | 7.0 ms |
| Event dispatch | 50.0 ms | 18.0 ms | 267.5 ms | 25.0 ms |
| Record scan | 55.5 ms | 22.5 ms | 264.5 ms | 27.0 ms |

All eight comparison cells met the predeclared faster criterion for these
samples. Both the control and math studies use the same compiler image on
each side. The identical-policy control left all eight cells unresolved.
With balanced mode held constant, enabling math changed the loop-chain
binary and reduced its median runtime from 41.0 ms to 9.0 ms. That was the
only cell in the math study that met the faster criterion. The three other
workloads produced byte-identical runtime images.

The scorer uses a 1% threshold, a 1 ms guard per observation, both run orders
and familywise control over eight cells and two directions. Medians describe
each side. The verdict depends on the guarded paired counts. The measurements
are workload and host specific.

- [Seed comparison scores](../benchmarks/apple-silicon-2027/seed-comparison.tsv)
- [Identical-policy control scores](../benchmarks/apple-silicon-2027/control.tsv)
- [Math policy scores](../benchmarks/apple-silicon-2027/math.tsv)
- [Scorer and collection protocol](ARCHIMEDES_STUDY.md)

## Compiler build and library examples

The compiler-build test compiles unchanged `fc44a18` compiler source five
times per side after warmup, with order alternated. Comparing `fc44a18`
against `62c5466`, median wall time fell from 16.73 s to 8.36 s and median
instructions retired fell from 186.79 billion to 105.77 billion. Median peak
resident size fell from 616,660,992 to 563,412,992 bytes. The resulting
12,037,376-byte signed executable and 239-byte advisory record matched
byte for byte in every build. This measures compiler preparation on a large
fixed source closure.

The independent library-call test compares the balanced callers of
`3e91488` and `62c5466` over seven pairs for each fixture. With the initial
provider, the direct-call medians fell from 112 ms to 58 ms and the relay
medians fell from 115 ms to 58 ms. With the updated provider, medians fell
from 116 ms to 57 ms for direct calls and from 113 ms to 58 ms for relay
calls. The same gate exercised provider and relay replacement, rollback,
and preservation of state across independent bindings.

- [Compiler-build observations](../benchmarks/apple-silicon-2027/compiler-build.tsv)
- [Library-call observations](../benchmarks/apple-silicon-2027/library-calls.tsv)
- [Compiler preparation](PREPARE.md)
- [Library-call optimization](ALIBCALL.md)

## Floating-point loops

Two later seven-pair studies tested pointwise updates on 16,381 values
over 2,048 passes. In the second, the median time fell from 229 to 10 ms
for f32 and from 213 to 13 ms for f64. The [loop contract, raw pairs and
compiler identifiers](AMAP.md) include the separate build cost and the
short tail case. Both sides used Sylor.

## Reproduction and scope

The native 70-suite gate passed for the pinned `62c5466` compiler on this
Mac. Bootstrap reached a byte-identical third-stage fixpoint from both the
original verified Apple Silicon seed and the rebuilt compiler. The native
launcher was added after these paired campaigns.

The companion `apple-silicon-2027-campaigns.tar.gz` contains trial plans,
captures, measurements, compiler pins and score tables. Exported metadata
uses logical compiler names. The plan and metadata digests bind the exported
forms. The first-party scorer reproduced all three original score tables
from the extracted archive with the original compiler image pins.

On an earlier, frozen compiler snapshot the edition 2027 checker reported
13,591 ownership diagnostics. All 1,573,393 diagnostic bytes matched a
separate build using linear lookup with a per-query memo table. This test
checks diagnostic preservation on that snapshot. The compiler project
continues to use edition 2026 while the migration proceeds.
See the [current platform and language support contract](SUPPORT.md).

## Reusing function effect summaries

Archimedes records direct calls and intrinsic effects once for each
function during its fixed-point computation. It retains declaration order,
recursive dependencies, indirect call handling and the existing checks on
`@total`. The [paired measurements](../benchmarks/apple-silicon-2027/effect-summary.tsv)
compare Sylor compiler SHA-256 prefixes `08eefe739545eac5` and
`ae52be66bf72a291` on an Apple M5. Corresponding builds emitted
byte-identical images.

Five self-build pairs reduced median time in `front.effects` from
241 to 122 ms and median instructions for the entire process from
106,047,020,789 to 104,443,585,936. Median peak footprint was
570,704,664 bytes on both. Overall medians were 5.11 and 5.01 seconds.
The wall-time ranges overlap, so these runs establish a gain within the
phase. Seven pairs each for the Adapt and Device examples retained the
same application build medians of 0.18 and 0.06 seconds. See
[the ordered slice results](AMAP.md#smoothing-and-a-complete-application)
for execution measurements on complete applications.
