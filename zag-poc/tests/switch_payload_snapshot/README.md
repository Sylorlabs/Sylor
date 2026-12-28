# Select the tag before copying a union payload

This is a **focused Linux x86-64 research experiment** pinned to Sylor
`b287e04fe118595f577f877fae29f70bb87a8133`. No production source or default
compiler flags are changed. The experiment does not include checked or
sanitized modes, pointer-derived subject storage, expression switches,
ambiguous capture ownership, custom layout, or multi-tag captured arms.
The whole CLI/typed pipeline was not rebuilt or verified.

The current emitter copies an entire union to stack scratch to match its
tag. This patch keeps the existing frame and single subject evaluation,
copies the tag, retains the source address through the compare/jump dispatch,
and copies only a known-width captured payload at the chosen arm, **before**
any user instruction in that arm. No capture means no payload copy. Captures
still point into scratch, never into the original source value. The copy is
shallow; descriptor backing references are not cloned. Legacy is still
available for any refusal.

The selected copy is not a general optimizer admission proof. In the
focused driver, production typed checks are not all present, and the
prototype's capture-projection checks do not prove every downstream
aggregate transfer is bounded. A production candidate needs to validate
the complete projection and transfer extent, plus precise semantic facts
about the source layout, source lifetime, and payload access. These tests
are positive evidence for ordinary valid input fixtures, not permission to
activate a general classifier on arbitrary source.

## What went wrong on the first pass

The first seed-built driver compiled, but the **base compiler arm** failed
before it could emit some ELF outputs. A native lifecycle witness isolated
an omitted nested field problem: a plan literal without the width-list
fields explicitly written left the nested record's old bytes in place.
Cleanup depended on that list's capacity even when no allocation had been
made. Set data to a null typed pointer, len and cap to zero, and preserve a
single release for fully or partly filled allocated lists. Test both
pre-allocation and post-allocation refusals interleaved with admissions in
the same owner. The first failed executable was not timed; its diagnostic
results are separate under [failed-first](failed-first/).

## Scope of the runtime controls

`bench/dispatch.syl` is one generated dispatch family, not a real parser
or a compiler self-throughput workload. The active object is assigned
once per 128 observations. Case 0 has no active capture, case 1 mixes
uncaptured/scalar/full captures, and case 2 selects the 28-word capture
every time despite the two cold tags remaining in the switch.
The independent Python oracle includes partial blocks and each observed
iteration. Minimum and maximum runtime seeds are tested before timings.

The optimized GCC C++20 controls implement the same input/output with a
`std::variant`. One explicitly snapshots the whole variant; one copies
only the live values. GCC is allowed to remove either copy because the
observables are the same. The additional Sylor source-level cached-summary
control explicitly computes each branch contribution when the active
event changes. It is a diagnostic counterfactual, not a compiler-selected
optimization or a competitiveness result for ordinary Sylor.

## Repaired gate and emitted-runtime result

The repaired focused driver built in 318.739 s using the pinned seed.
The ownership cleanup fix passed the small native lifecycle control and
all 60 compiler/native checks (12 inputs × stock, base/count, snapshot/count).
Admitted code changed only for four inputs; base and all refusal-only
outputs stayed exact stock bytes. The mixed same-owner fixture admitted
two switches and refused two (subject and capture); counted and uncounted
ELFs were identical. The additional nested scalar projection fixture
passed stock strict and both focused modes, preserving capture and owner
writes in both directions. See the [reproducer and exact gate](focused/README.md).

For each shape and size, 12 randomized paired process groups ran on CPU 4.
The five binaries agreed with the independent oracle on 270 preflight and
360 timed executions; warmups also checked the same oracle. Numbers below
are the median of the paired speed ratios, with whole invocation time.
The last column is time of Sylor snapshot divided by optimized GCC selected.

| Active captures | Iterations | Snapshot vs. Sylor base | Faster pairs | GCC still faster |
| --- | ---: | ---: | ---: | ---: |
| None | 1,000,001 | 2.06× | 12/12 | 2.08× |
| Mixed | 1,000,001 | 1.23× | 11/12 | 4.22× |
| Full width | 1,000,001 | 1.06× | 7/12 | 6.92× |
| None | 3,000,001 | 1.89× | 12/12 | 4.45× |
| Mixed | 3,000,001 | 1.38× | 12/12 | 6.03× |
| Full width | 3,000,001 | 0.98× | 6/12 | 16.68× |

Full-width copying is still necessary in this candidate and shows no
repeatable win. The measured interval crosses parity at both sizes, so
the protected no-loss floor is not established even without the incomplete
admission proof. Defaults stay unchanged.

Disassembly confirms the same benchmark frame (1,752 bytes), but moves the
28 payload qword loads and stores from before the tag branch to inside the
full-capture arm. The scalar arm takes one payload word; the uncaptured arm
takes none. This does not remove the existing assignment copy on each new
event.

The emitted GCC kernels (both C++ source modes) avoid union payload stack
copies in the hot loop, specialize the shape paths, and combine the wide
payload sum into register arithmetic once per 128-observation block. Sylor
still rereads and sums fields on every wide observation. The manually
cached Sylor diagnostic made the large wide case 5.18× faster than the
snapshot variant, with GCC still 3.01× faster. That explains a major part
of the gap, not all of it. The cached control is a different source program,
not a Sylor compiler transformation.

To rerun the runtime test, compile the same `bench/dispatch.syl` through
the verified driver's `base` and `snapshot` modes, and make sure the
snapshot count is one. Build `bench/dispatch.cpp` with the GCC flags in the
[evidence directory](evidence/) with and without `-DWHOLE`. Use the untouched
focused driver to produce the optional cached variant from
`bench/dispatch-cached.syl`. Then run `python3 bench/measure.py BASE SNAPSHOT
GCC_WHOLE GCC_SELECTED NEW_OUT --cpu 4 --sylor-cached CACHED`.

## Compiler self-application to test next

The local-union experiment refuses real pointer-backed compiler Node
subjects. Separate [source-pinned baseline evidence](ast-next/README.md)
confirms an exact compiler opportunity: `node_code` only consumes a tag
but its native body copies 28 unused payload words per call. The parser
corpus executes that exact body 37,143 times. Preserve the exact stable
tag mapping and access checks; demonstrate emitted improvement on the
actual parser frontend, not inference from a seed-built driver's runtime.
