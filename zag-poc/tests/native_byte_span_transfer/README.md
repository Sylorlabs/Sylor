# One span proof for two byte transforms

Run `bash replay.sh /path/to/pinned/sylor/zag-poc /new/output-dir`.
This is a focused parser-and-native witness, not a pass in the normal compiler
or a change to any production source. The two source routines are test
kernels, not whole RGBA or audio applications.

The real pinned parser's AST and exact-root origins admit a private routine
with two slices, i32 offsets/count, a typed zero induction variable, strict
upper limit, and one +1 increment. The applied byte transform is read from
the AST, not chosen by name: `src[from+i] ^ 165` and
`src[from+i] & 31` are the only two allowed and independently tested shapes.
Extra statements, opaque effects/trapping operator changes, cast or width
changes, stepped bounds and mutable limits are outside the admitted shape.
Rename/trivia is allowed. The resulting ordinary source plus the generated
wrapper is independently built with the strict native CLI.

On a positive admission, offsets and n fit the original supplied extent
using subtraction, and touched ranges are disjoint half-open windows of
trusted slices with live backing owned by the caller. This proves
`0 <= i < n`, `to+i < dst.len`, `from+i < src.len` and the +1 latch fits i32.
For the largest possible count, i advances from INT32_MAX−1 to INT32_MAX
and exits without another increment. Address arithmetic is separately
bounded. The two bit operations are total for u8, and the raw-pointer
version performs the same ordered indexed stores/reads, removing per-byte
source checks only within the successful guard. Negative, empty, overlapping
or short inputs call the original unchanged; the experiment does not replace
an original mid-loop trap with an unconditional early rejection.

Evidence: 366 exact full-buffer native pairs against independent forward
replay; 162 selected bounded raw loop, 106 forward-overlap examples actually
differed from bulk snapshot semantics (kept in original path), 26 AST
negative cases, and eight short-window fallbacks exactly matched observable
process return/stdout/stderr. Return/output matching does not independently
prove private memory state after a process trap; that path invokes the same
original code. No timing, compiler integration, C/C++ comparison or default
claim. Next step: separately time a pair of nontrivial ordinary kernels and
teach the source-to-machine compiler to carry the checked span certificate
at the exact dominating control-flow edge.
