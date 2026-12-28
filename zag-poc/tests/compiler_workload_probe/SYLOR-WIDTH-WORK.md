# Do less work for the same i32 result

No source workload was rewritten. Both candidates run exactly the same
recurrence steps and stencil cells. On pinned renamed Sylor source
`b287e04fe118595f577f877fae29f70bb87a8133`, the old signed width
normalizer computes the canonical 64-bit value in five instructions and
writes both RCX and flags. Baseline x86-64 MOVSXD computes the same
register value in one instruction, but preserves those side outputs.
Replacing the old sequence everywhere is therefore not safe.

This isolated source-driver trial keeps a first-class RAX signed-width
marker until selection. With the trial disabled each marker expands to
the exact old sequence before register allocation and optimization. When
enabled, each may use MOVSXD only if a bounded straight-line scan
proves RCX and flags are overwritten before either can be read.
Branches, labels, calls, unknown kinds, partial writes and unresolved
live values cause fallback. A later marker is treated as preserving
both side outputs during the scan, so selecting multiple adjacent
markers cannot accidentally rely on a clobber that another selection
removes. This is a local and conservative experiment, not a full
function-level representation pass or an upstream default change.

The patched compiler source is research-only: its marker is consumed
by the accompanying isolated driver before optimization. Do not apply
this patch and use ordinary znc as-is. The encoder refuses a leaked
marker without emitting bytes. The selection does not need a CPU
feature beyond x86-64.

## Work counts, not just ratios

The explicit legacy mode emitted byte-identical loop, ray and stencil
ELFs to the independently built unmodified source-route driver.
Current-source scalar recurrence: **74 → 47** instructions on the
successful backedge (from condition load to unconditional back-edge),
using the same trip count. Five of ten static signed-width sites use the
short instruction (all five are in that backedge); two remaining
legacy normalizations are also in the backedge. Stack traffic wasn't
fixed: frame accesses remain at six and push/pop count rises from six
to eight after the existing optimizer chooses a different local
form. This is not yet GCC's six-instruction recurrence.

| Input | Eligible sites | Retained legacy sites | Executable text bytes (entry to end) |
| --- | ---: | ---: | ---: |
| Scalar recurrence | 5 | 5 | 2,813 → 2,688 |
| Ray tracer | 8 | 61 | 23,580 → 23,377 |
| Jacobi stencil | 39 | 64 | 12,147 → 11,209 |
| Signed edge holdout | 11 | 15 | not measured |

These are static selection counts, not measured retired instructions.
Correctness: independent signed wrap/divide/widen/call/index oracle
matched 100 pairs; direct-ZIR signed division/overflow (exit 62),
shift signedness (exit 0), and volatile widths (exit 42) preserved
expected results. Synthetic encoder control checked low and extended
register bytes, fail-closed leaked marker, RCX-use refusal, condition
use refusal, later-marker refusal and rejection when IMUL is the only
partial flag writer.

## Reproduce

Apply `sylor-width-marker.patch` to an isolated main checkout pinned
above. Copy `sylor_width_selection.syl` to
`zag-poc/selfhost/native/research_width_selection.syl`, and
`sylor_width_driver.syl` to `zag-poc/selfhost/native/research_width_driver.syl`.
Build the latter with the pinned seed, `--no-zagd --no-analyze
--no-foreground-cache` (3m59.7s here). Driver file SHA-256
`a209a94530e24accf25ed725d989db6821a6bcf0154441bdb157e080090140fa`.
Use `DRIVER INPUT OUTPUT legacy` and `DRIVER INPUT OUTPUT short` on
the existing scorecard inputs. Copy `sylor_width_holdout.syl` into the
isolated checkout's `zag-poc/tests` so its explicit std import resolves.
Put legacy, short and prior optimized references in one directory as
`{loop,ray,stencil}-{legacy,short,ref}` and holdout with both Sylor
suffixes. Run `sylor_width_trial.py BINARIES --cpu 1 --csv FILE`.

The narrow encoder unit needs neither the whole parser nor codegen.
To reproduce it, swap the selection file's ncodegen import for isa,
copy the exact `cg_emit_sext_i32_legacy` function from the patched
ncodegen into that test selection, and point the unit fixture at the
narrow selection. Assemble with the pinned seed and run; expected
exit is 0. The wider attempt to compile this unit through the full
focused driver importing ncodegen was stopped after 100 seconds;
the successful narrow test used the same selection and encoder source.

This trial is focused source-to-ELF, not a rebuilt ordinary CLI,
release gate, or proof of no regression. A better durable implementation
would keep typed-width facts through local storage/joins and use
canonicalization only when a consuming operation needs it. It should
also reduce, not just rename, the stack traffic.

## Runtime

Twenty-four paired triples, every execution order represented four
times, CPU 1 on Xeon Platinum 8573C. Runtime includes process startup
and output, not builds. The optimized C/C++ references are the same
algorithm and flags as in the separate runtime scorecard. All 288 runs
matched expected output. The narrow encoder test ran briefly on
another core during the beginning of the experiment. See [raw pairs](sylor-width-paired.csv).

| Workload | Legacy median | Short median | Optimized C/C++ median | Paired short speedup | Remaining reference lead |
| --- | ---: | ---: | ---: | ---: | ---: |
| Scalar recurrence | 427.449 ms | 222.061 ms | 68.773 ms | 1.908× | 3.243× |
| Ray tracer | 362.787 ms | 365.732 ms | 83.947 ms | 1.003× | 4.437× |
| Square stencil | 183.422 ms | 179.261 ms | 11.773 ms | 1.025× | 15.057× |
| Odd stencil | 240.691 ms | 233.816 ms | 14.138 ms | 1.037× | 17.060× |

The ray result is a tie, not a protected non-regression proof.
The stencil reductions are modest because the dominant address,
stack and numeric transfer work is still present. The loop decline
in instruction count is a genuine same-source runtime gain. This
does not justify turning the prototype on in the normal compiler.
