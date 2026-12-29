# Forward the result destination instead of copying the result
Run `bash replay.sh <pinned zag-poc> <new output directory> <CPU>`.
The exact x86-64 experiment covers one arm of the existing range benchmark and
a second real standard-library provider, `utf8_decode_error`. Both compile
from ordinary strict Sylor source with the pinned seed.

Sylor's private x86-64 aggregate-return convention passes the result
destination in R10. The baseline wrappers allocate a temporary destination,
call the producer, then load and store every word back to their caller's
destination. Each altered image loads its caller destination from the saved
slot *after* all actual arguments are evaluated. It passes that destination
to the unchanged CALL and skips only the copy. Frame size, stack alignment,
call address, RAX return pointer, error status and epilogue are unchanged.
The range arm removes three returned-word loads and three stores; the UTF-8
relay removes four of each. These do not count the remaining caller-side
copy or claim the dispatch is eliminated.

The verifier checks complete values against an independent oracle, including
the unpatched range arm. The UTF-8 wrapper evaluates two observable arguments
in order before calling the producer, and divide-by-zero in the first leaves
the second unevaluated; both paths must preserve the trace and trap. A mutant
that elides the copy without changing R10 must be detected in both programs.
A C alias falsifier shows why the low-level transformation cannot blindly
forward even an identical layout: the producer can observe its first output
write through other live input storage and change its second word. That is a
model of conflicting destination/input observations, not a claim about a
specific ordinary Sylor assignment alias.

A general lowering must bind the actual direct target, exact aggregate ABI
and full write extent, and prove the original destination is private/unobserved
throughout the producer call or cannot alias anything it reads or exposes.
Only then select the destination after argument evaluation. Preserve ordinary
return/cleanup sequencing; initially decline extern/indirect calls, error or
optional conversions, escaping destinations, defer and unproved partial writes.
The receipts below are exact fixtures, not a typed general compiler pass.

## Recorded run
AMD EPYC 9V74, CPU 2. 4,492 range tuple checks, 160 UTF-8 tuple and
argument-trace checks, 40 ordered divide-by-zero trap checks. Both
copy-only mutants and the alias counterexample were detected. The UTF-8
producer disassembly shows stores at offsets 0, 8, 16 and 24 into the
incoming R10 result block, independently of the zero-valued fields in the
test output. Runtime evidence is only for the bounded harness.
360 paired timing rows include the byte-identical baseline copy. The
control moved by about as much as the candidate on several fixtures;
there is no reliable runtime win or performance-floor pass here.
