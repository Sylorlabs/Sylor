# Can emitted stack use replace the x86 frame pre-scan?

This is an evidence pass, not a production frame-size change. The prior
diagnostic found the pre-scan took 3.4–3.6 seconds on two focused compiler
inputs. Emission already chose the final size in 79% of observed functions,
but the result was not an independently usable rule for skipping the scan.

This probe walks the raw x86 instruction interval after lowering the body,
defer/errdefer and async cleanup, between the prologue reservation and
epilogue. Recognized fixed-width RBP-relative operations are checked against
both the emission-only and current reservations. Positive aligned scalar
reads starting at RBP+16 are counted separately as possible incoming
arguments, not locals. A fixed local access must lie entirely inside
[-frame, 0), including its full width. RBP/RSP address materialization,
unrecognized opcodes and unmodeled RSP memory forms exclude a function
from the narrow diagnostic shape. Extern/dynamic, object, checked,
sanitized or async modes are also outside that shape. Neither passing
the direct check nor qualifying for this shape proves indirect pointer
extents, call alignment, validity after register allocation, or that all
observed excess padding is dispensable.

## Reproduce

From the repository root apply `frame-access.patch` with
`git apply --unidiff-zero`. Copy the accompanying `frame_access_shadow.zag`
into `zag-poc/selfhost/native/` for this experiment. Build the same focused
`selfhost/native/peephole_source_probe.zag` on baseline and instrumented
source using the pinned seed and `--no-analyze --no-foreground-cache --no-zagd`.
Run `frame_shadow.py BASE DIAGNOSTIC --cpu 1 --repeats 1 --access --csv FILE`.
The extra walk is diagnostic overhead, not an optimized candidate or a
substitute for a normal CLI bootstrap. Run the standalone
`frame_access_controls.zag` with the same seed and flags. It audits crafted
instruction descriptions, not execution of intentionally invalid machine
instructions: a deliberately smaller bound, a store beyond the low bound,
a vector store straddling the top, a positive incoming argument, an
address passed to a call, a frame-pointer copy, RSP-relative and unknown
instructions all exercise separate outcomes.

## Results

| Compiler input | Functions in narrow shape | Their scan time / total | Recognized direct local accesses | Out of emission-only bound |
| --- | ---: | ---: | ---: | ---: |
| Parser/encoder | 455 / 997 | 345 / 3289 ms | 57,499 | 0 |
| Pixel backend | 461 / 1011 | 361 / 3493 ms | 58,875 | 0 |

Of the 455 and 461, respectively 374 and 379 had the same reservation as
before. 506 and 514 total functions had frame-address mentions; 120
in each workload used at least one unclassified instruction form (buckets
can overlap). The `address_escapes` count is a syntactic exclusion,
not escape analysis. All eight protected fixtures executed with expected
output/exit status and all ten ELF outputs were byte-identical to baseline.
The standalone negative-control binary exited 0.

Pinned CPU 1 (Intel Xeon Platinum 8573C), single focused compilation pair
per compiler workload. Diagnostic driver SHA-256
`dfd50fe3a88eb2866a7f93a0c4eb61646c919bdb6633961301ab4dede998058e`.
Control binary SHA-256
`ebfb2cd1f69297befd562e5a3b85a166f9ae28c502d1566e355204e38990d0da`.

The easy direct-only shape covers nearly half the functions but only
about a tenth of the measured scan time, before paying for any replacement
check. Don't promote a broad frame shortcut or chase a better percentage
by whitelisting unverified operations. The higher-leverage structural
experiment is to carry a slot identity and byte extent at address creation
in lowering (start with aggregate call argument copies and sret buffers);
prove each use against that existing slot while provenance is still known.
Fall back to the legacy sizing rule when provenance is lost. In particular,
the absence of a direct out-of-bounds access is not evidence that an
aggregate copy through another register fits.
