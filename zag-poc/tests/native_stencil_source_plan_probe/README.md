# Closed-source stencil schedule certificate

This is a research **source checker/generator**, not a change to Sylor, Freedom,
or the ordinary CLI's defaults. Its input is `full.syl`, a complete ordinary
full-grid, two-buffer program with no clipped path, plus a separate observation
contract. It recognizes a useful but intentionally small family: one private
square fixed-point stencil, immutable zero boundary, one final point, and a
closed, exact lifecycle shell. It parses a variable nonnegative, typed sum of
unique constant cross offsets and a positive integer divisor from ordinary
source. The shell and contract structure are fixed. It does not infer arbitrary
effects, aliasing, input/output meanings or program equivalence.

* The shell comparison is whole-source token equality outside the two
  arithmetic holes, not equality of source bytes; a second fixture uses
  different positive weights, ordering, divisor, support and formatting.
  Only the scanner's narrow ASCII token set and `//` comment form are
  accepted. The independent shell template has a pinned SHA in the checker.
* Matching the complete shell proves the expected source producer and exact
  load, allocation, store, swap, observation and free sites within this
  family. It prohibits aliases introduced by the program, extra observers,
  closures, calls or imports, and alternate output provenance. Runtime
  allocation disjointness on success and the pinned native ABI are premises.
  In the actual build harness the sole explicit import `std/rt.syl`, edition
  manifest and checked-in compiler bytes are pinned and verified. The shell
  proof does not apply to a different resolved closure.
* Per recurrence, each cast/source index/modifier is checked. All operands
  are 0–65535, all weights positive, their sum is at most the divisor and
  the largest product/prefix sum fits i32. Arithmetic and intermediate
  integer division execute unchanged. The maximum logical index is 262,143
  and the two original qword allocations and runtime file checks are retained.
* Let `R` be the Chebyshev radius of extracted offsets. For stage `t`
  (zero-based), write only the interior clipped box at radius
  `(steps-t-1)*R`. Each loaded predecessor is in the preceding box at
  radius one increment larger or is an immutable boundary. The initial
  support at `steps*R` is loaded from the exact file representation, and
  needed boundary cells are initialized in both buffers. Induction proves the
  final point after all original swaps is unchanged. For a center-only
  recurrence, `R=0` and even the first box is a point.
* Reconstruct the certificate from the input during rendering and reject
  edits to it. On source/contract refusal or `--stock`, return **exact
  input bytes**. A generated program still runs the original full schedule
  for zero steps, N=3, or boundary-only observation. This is a structural
  fallback, not a measured performance policy. The reduction is in
  initialization loads/writes and updates, not file size, allocation size,
  or per-cell backend throughput.

## Reproduce (outside any checkout)

```sh
python3 -B verify.py /path/to/pinned-zag-poc /new/external/work --cpu 2
```

Pinned repo HEAD is `b287e04fe118595f577f877fae29f70bb87a8133`. The verifier
copies and checks the exact runtime/module snapshot, builds stock and emitted
source with the same ordinary strict 2026 seed, and writes a JSON evidence
file under the external work directory. No full compiler build, experimental
backend, timing or C++ remeasurement. Requires Python 3 and ordinary Linux
x86-64 seed/affinity. The source-only helper

```sh
python3 -B plan.py full.syl contract.json /new/output.syl
```

writes a **source proposal only**; it does not bind or resolve imports, so
run the verifier (or reproduce its exact dependency binding) before using that
proposal as checked output. The helper does not overwrite existing output files.

## Actual checks and limits

The archived run made 368 native checks across eight ordinary emitted images
and 336,000 independent geometric endpoint checks. Three positive recurrences
have 56 valid cases each on both stock and clipped output; five invalid input
checks per image also match, and two real stock semantic mutants demonstrate
the required outside-scope behavior (extra observation `64\n0\n`; stale
observation `128\n` vs expected correct 80). A reach halo witness returns 1
and max-value and intermediate floor witnesses return exact values. The checker
returns untouched stock bytes on 31 malformed/out-of-scope source or contract
mutations plus opt out; unsupported potentially unsafe source variants were
not built or executed. Five corrupt-authority cases refused, and the
post-build hardening additionally refused a modified shell spec without
changing any previously tested generated source or ELF.

Source-geometry counts on 256×256, T24 are 1,548,384→18,424 (center) and
1,548,384→5,521 (near edge). The weak 9×9 T24 case is 1,176→1,064 and performs
the same number of initial loads. These are logical update counts, not
hardware counters or runtime measurements. Both paths read 131,072 input bytes
and request the same 1,048,576 bytes of scratch in the 256×256 case. This trial
has no performance-floor result, no broad optimizer admission, and no claim
that a general Sylor program or compiler now beats optimized C++.
