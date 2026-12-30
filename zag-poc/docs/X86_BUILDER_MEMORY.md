# x86-64 preparation memory

The x86 driver owns each instruction stream from lowering to encoding. It
releases the raw stream after register allocation, or after the vector pass
has replaced it. It releases the vector-width intermediate after vector register
allocation, and releases the register allocation and optimization outputs
after their last readers. Native views retain the instruction counts and the
final instruction stream they display. Hot patching keeps its original
scalar pipeline. Object and executable encoding keep their existing output
formats and relocation handling.

The driver skips the two vector passes only if the target and width
contract agree and no instruction has a vector field according to the
existing descriptor. The scalar stream stays in place. Streams containing
vector operations and unsupported vector targets still enter the original
passes and retain their refusal checks.

Several hot x86 declaration queries initialized output records with small
heap-backed lists, then overwrote the records with borrowed declarations.
Empty records now serve as the output slots. Lookup order, types and numeric
lowering are unchanged.

## Verify

Build the Apple Silicon reference from the same checkout as the candidate.
The `x86-builder` comparison applies a reverse overlay in a new directory.
It restores the earlier instruction lifetimes, unconditional vector passes,
declaration query placeholders and generic lookup. Both builds use the
same current encoder and checked allocator rules.

```sh
ZNC=/path/to/after bash tools/build-comparison-compiler.sh x86-builder /tmp/sylor-builder-before
BASE_ZNC=/tmp/sylor-builder-before/archimedes ZNC=/path/to/after bash tests/run_x86_builder_memory.sh
ZNC=/path/to/after bash tests/run_vector_pipeline.sh
```

The focused test compares x86-64 scalar, vector-on, vector-off, checked
and relocatable object bytes and the native vector views. With the matching
reference it checks both checked PIE and fixed images. Revision `749009d`
changed edition-2027 x86 allocation checks to use the logical request
length. Its instruction changes explain why adjusting the image layout
alone leaves a mismatch against the historical pre-builder compiler.

For the full comparison, run both compilers from the same frozen compiler
source directory. Give each run a fresh output filename outside the source
tree and use an existing empty directory for PATH.

```sh
env -i PATH=/path/to/empty /usr/bin/time -lp /path/to/compiler \
    selfhost/native/znc.syl --target linux-x86_64 \
    --no-zagd --no-analyze --no-foreground-cache -o /path/to/output
```

Compare the ELF images with `cmp`. The Linux images were cross-emitted
on macOS. The native macOS bootstrap verifies that building the compiler
again yields identical bytes.

## Eight-pair integration check

On an Apple M5 with 24 GiB of memory and macOS 26.6.2, the native compilers
from revisions `01f8b48` and `2ae221f` each compiled the compiler source from
`2ae221f` to Linux x86-64. The earlier build ran first in odd pairs and
second in even pairs. We used the command above with a fresh output for
every build and an empty command search path. Other system work was allowed.
The [16 individual measurements](X86_BUILDER_MEASUREMENTS.tsv) include
both memory measurements from macOS and the instruction counts.

| Metric | Earlier median | New median | Reduction |
| --- | ---: | ---: | ---: |
| Elapsed time | 11.245 s | 7.020 s | 37.6% |
| Retired instructions | 213.87 billion | 145.01 billion | 32.2% |
| Peak memory footprint | 3.137 GB | 2.215 GB | 29.4% |

All eight pairs improved on all three metrics. All 16 output files passed
`cmp` with the first one. Each ELF was 11,770,259 bytes. The table
measures the cost of producing that file. It provides no evidence about
the speed of a user's executable or about competing compilers.

| Artifact | SHA-256 |
| --- | --- |
| Earlier macOS compiler | `70f5b5b2daf5eb6a32d5c793ad9b459ceabcb82da3914800aa432269ef3a75ea` |
| New macOS compiler | `2458d93d7ab2291e0ad9ac0c7360833637641e46561968493016568aa2e7a53f` |
| Linux x86-64 compiler output | `5160fe178d89d525fa93153cab414bd262c1bc3969007a2fd4a2bdf0d3083bde` |

Set `SYLOR_BEFORE_X86_BUILDER` to the absolute path of the matching
comparison compiler when running `tests/run_sylor_2027.sh`. Without that
optional reference the focused gate checks repeatability and distinct
vector modes.

## Earlier development measurements

Three serial pairs on Apple Silicon used the same frozen source and options.
The full x86-64 ELF outputs compared equal on every pair.

| Measurement | Before median | After median |
| --- | ---: | ---: |
| Wall time | 11.80 s | 8.02 s |
| User CPU time | 11.43 s | 7.74 s |
| Retired instructions | 213.13 billion | 144.55 billion |
| Darwin peak memory footprint | 3.132 GB | 2.212 GB |

The first pass shortened stream lifetimes and removed the placeholder
allocations. A quiet three-pair comparison of that intermediate compiler
had median wall time of 11.81 s versus 11.50 s before the change. The final
patch also uses the existing declaration index for the generic-template
check performed at ordinary x86 call sites. That eliminated repeated full
declaration walks without changing the exact-name predicate or the small
program's direct-scan fallback.

An eight-pair run of a one-function executable had median wall time of
0.10 s on both compilers. Median user CPU time was 0.095 s before and
0.100 s after, within the observed range of the time tool. The emitted
ELF bytes matched. The local cache smoke tests reported an unavailable
cache, so they confirmed byte parity only with a fresh lowering.
