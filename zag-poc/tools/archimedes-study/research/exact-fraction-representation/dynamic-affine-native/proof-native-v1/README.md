# Proof-owned exact affine native leaf V1 — verified stage1, not promotable

STATUS.txt records later actual native evidence; the preserved source receipt/model receipt and original design/checklist below describe the earlier prebuild scope. Do not interpret the old source-only wording as a denial of later actual machine evidence. V1 passed the prior 223 changing-input/892-output native gate and 257 rows ×12 outputs on each compiler, but an actual focused source-identity mutation witness still admits a stale proof. That failure blocks promotion, and V1 is not a completed compiler pass. V2 and combined admission research are separate.

The actual D48000 kernel shown in native-settle-disassembly.json has 17 decoded instructions in a different enclosing fixture than the old 103-instruction bulk application. This proves a codegen shape, not end-to-end or same-image timing. The corrected ABI fixture passed after the original driver failed compilation because of nonexistent R_R13/R_R14/R_R15 helpers. Both versions are retained. The source-mutation-gap fixture exit 0 means it reproduced a failure, not successful source-validation.

Reproduction: on an isolated 768af7d checkout apply dependency-runtime.patch then xrl-proof-native.patch; see source-receipt.json for exact dependency and postimage hashes, STATUS.txt for actual build invocation. Use arbitrary/run.sh with clean scratch and the prior runtime compiler plus candidate; copy focused source into the patched zag-poc root as documented below. The prior gate expects the prior fixture source and manifest (original-sylor.mod is preserved; use as sylor.mod in disposable fixture). receipts/ records observed logs/exits and consumed image fingerprints; scratch path strings in copied logs/disassembly are replaced with placeholders, and disassembly trailing whitespace is normalized. The original artifact SHA manifest is retained as historical provenance, not a manifest of the committed subset; binaries and caches deliberately absent. No runtime bypass or default selection.

Dependency: exact 768af7d source with verified xrat-runtime runtime.patch
applied first (dependency patch and source digests in source-receipt.json).
The native compiler used in the prior bulk scorecard is the verified xrat
experimental stage1, not an ordinary promoted language implementation.
This source patch applies to that postimage, not untouched origin.

Actual archived baseline: Sylor kernel 0x401659..0x401826 contains 103 decoded
instructions, 9 RBP memory accesses, 10 pushes, 7 pops, six full mask/xor/sub
sign-extension sequences, one IDIV, zero/-1 checks and an extra q*48000
multiply. Actual optimized C++ arithmetic 0x1236..0x126d inlines loads with
three MOVSXD, one IDIV and also recomputes q*D before branchless SETG/add.
baseline-disassembly.json carries exact old image/disassembly digests and
instruction records. Candidate emitter predicted for this exact 3-arg
coefficient vector: 16 Instr records incl label, 17 x86 decoded instructions
because existing IDIV and SETCC each expand to two; no frame, pushes, local
slot traffic, q*D or denominator checks. This count is predicted from
source only, not actual emitted machine code or timing. C/C++ remainder
equivalent-plan control should use q=n/d; q+(n%d>0) along with original
optimized natural inline control; no assumption C++ cannot use remainder.

Producer stores the existing successful normalized XRL witness in an owned
compiler-local list, referencing the exact original and fallback rewritten
AST nodes. This is not an annotation-based matcher or source name shortcut.
At the ordinary fixed unchecked experimental x86 AST backend's pass2, after
decimal/other AST preparation, a consumer admits only unique exact postimage
node and source identity, scalar i32 signature and i64 result, matching
parameter/body backing identity, exact bounded generated fallback AST shape,
and independently checked representation bounds. It consumes the plan once
and does not re-evaluate the source algebra. The original AST lowering is
still available if an intervening pass clones/modifies the node, a symbol is
ambiguous, source name reserved, body/parameter types change, or any guard
fails. Public/closure/entry/reserved names conservatively fall back. No
canonical language/semantic change or widening of existing explicit marker
or target/safety admission. Compiler-owned plan backing list freed on both
normal and early no-main exits; node/parameter arrays borrow stable live AST.
No default plan allocation for programs without admitted marker.

Given bound sum abs(coeff)<=1e9, |bias|<=1e9, for signed i32 including MIN
the exact all-prefix bound is 2147483649000000000 < INT64_MAX. Positive
1<=D<=1e9, zero denominator impossible and quotient overflow impossible.
The machine uses RAX accumulator, R10 term, R11 coefficient/divisor, all
caller-saved. Incoming ABI GPRs are read exactly once if coefficient nonzero;
seventh/eighth are the actual SysV entry word loads RSP+8/+16 (no prologue,
no modification RSP); high garbage bits are disregarded by MOVSXD. Native
IDIV consumes signed numerator in RAX via CQO and provides signed remainder
RDX; ceil = q + (r>0). D=1 returns accumulator with no rounding. RDX clobber
only after all ABI inputs consumed. No callee-saved/async/argv/sret register
changes. Existing K_SETCC sets and zero-extends condition byte. The new
K_SEXT32 has exact baseline ISA op encoding, no EFLAGS effect and explicit
forward constant invalidation, register read/write/liveness, rbp-write and
scalar/vector class contracts; existing peephole passes copy it unchanged.

Model (model.py) ran independent exact Fraction checks on arbitrary affine
vectors/adversarial high-word ABI inputs, signed i32 extrema, both stack
argument positions, denominator-one/zero-coefficient/positive and negative
remainder cases. model-receipt.json records 25,843 passing model comparisons,
9 proof refusals, two falsifying bad remainder/stack shortcuts and all 256
reference MOVSXD register encodings decoded by actual objdump. This checks
our mathematical schedule and reference bytes, not the actual Sylor compiler
encoder or real machine execution.

Proposed native acceptance: fixtures/run.sh with verified xrat experimental
compiler as BASE and future candidate compiler. 257 runtime input tuples,
12 independently expected output lines each, 3084 lines/compiler including
one through eight args, negative divisor, repeated inputs, denominator one,
zero/all-cancelled coefficients, coefficient/bias limits, stack positions,
public fallback and old typed integer division. Native source has not yet
been parsed/built; if baseline typing refuses a fixture, record it and adjust
only by same semantics, do not bypass checking. Retain prior runtime.patch
full native gates and legacy byte identity. focused/encoder_contract.syl and
focused/sidecar_identity.syl provide actual encoder/layout and clone/mutation/
reuse tests for later approved focused build; copy to patched zag-poc root for
their relative imports. For future protected assembly validation check actual
leaf labels and physical instruction counts/stack references, 7+/8+ caller
preservation, no operation from fallback introduced. Compare full previous
bulk scorecard correctness on same rows, same-plan optimized C/C++ separately,
only after actual new compiler verification and approved quiet paired timing.
No default, build, timing, release or push performed here.
