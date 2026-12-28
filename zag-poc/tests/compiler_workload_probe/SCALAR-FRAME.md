# A real, opt-in frame pre-scan skip

The focused Linux x86-64 source-to-ELF driver now has an experimental fourth
argument: `frame-skip`. Eligible functions bypass the old frame pre-scan and
the separate async detector; the admitted syntax cannot spawn an async task.
The prologue keeps its existing reservation instruction and its existing
post-emission fixup. Its immediate uses the aligned lowering high-water.
Unsupported functions use the untouched frame scan. This patch is not a
normal CLI flag or a default change.

Admission is deliberately narrow: root ordinary i32 helper, up to six i32
parameters, explicit i32 locals, local-only reads and assignments, structured
conditionals and counted loops, scalar returns. No unknown/foreign bindings,
address-taking, same-name declarations, annotations, aggregates, or calls.
In particular, division, remainder and shifts are not accepted simply
because they lack an explicit call node. Eligibility includes at least one
loop, so the result cannot be confused with the earlier frameless leaf path.
The narrow grammar evaluator is still a bounded extra traversal, not free
proof metadata.

After emission, check raw frame-relative operations and fail closed on
address derivation, incoming stack arguments, direct calls, unsupported
opcodes, or accesses outside the aligned reservation. The existing error
route refuses ELF publication on failure; the research-only
`frame-skip-reject` setting deliberately checks with a zero bound to test
that path without emitting invalid executable bytes. The verifier walks
raw instructions, so this is not a claimed compiler speedup. A later
implementation should use earlier typing/slot facts and measure the cost
of its checks against the work removed.

## Reproduce

Copy `scalar_frame_pilot.zag` and the existing `frame_access_shadow.zag`
from this directory into `zag-poc/selfhost/native/` and apply
`scalar-frame.patch` with `git apply --unidiff-zero` at the repository root.
Build `selfhost/native/peephole_source_probe.zag` using the pinned seed,
`--no-analyze --no-foreground-cache --no-zagd`. Run
`scalar_frame_trial.py DRIVER --holdouts` from the Zag project.
The mixed source exercises the admitted scalar loop and three unsupported
helpers (a struct return, division, and shift) through the same entry point.
A Python arithmetic oracle compares five outputs per input. An independent
disassembly check verifies the first function's encoded frame, including
saved-register pushes added by register allocation, and inspects its
frame-relative accesses. It also requires that the deliberately invalid
bound cannot publish an ELF. It is not a generalized ABI or liveness proof.

## Result

The pilot actually skips the old scan for `spin`; `pair`, `divided`,
`shifted` and `main` report legacy fallback. 128 independent five-result
cases passed per path. Both mixed-module ELFs were byte-identical and the
encoded function had a 56-byte subtraction, 24 bytes of saved registers,
and eight checked RBP-relative accesses with 80-byte maximum depth. The
zero-bound negative control returned the compilation error without creating
an executable.

The parser/encoder and pixel compiler holdouts remained byte-identical and
skipped zero scans (997 and 1011 non-leaf fallback functions respectively).
This narrow pilot therefore does not improve the measured compiler-on-compiler
workloads. Expanding a grammar by guesswork is not the next performance move;
a reusable typed fact boundary, including aggregate ABI and local slot
extent evidence, is needed to reach the work those inputs actually do.

Focused driver SHA-256:
`35ad9da78fc5caafc7dc97530b475dad29aa23c30a4148f8056bae2a1196b79b`.
