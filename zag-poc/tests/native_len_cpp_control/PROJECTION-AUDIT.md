# Decision: project the checked value before trying to share generic bodies

For the exact ordinary x86-64 `std/list.len` case, do **not** start
with representation-key preclone merging. The stock three-specialization
fixture already falsifies “same aggregate shape + field offset + source
return implies same machine body.” The i32 body uses EAX with sign
normalization, while the u8/i64 bodies use RAX. Even the two identical
bodies have different entry addresses today. Matching whole-body bytes
after lowering doesn't prove they may share the same address, does not
remove caller snapshots/argument staging, and arrives too late to save
cloning/lowering. A preclone representation key would need a genuine
proof of the final target-specific normalized operation and ABI; merely
using source layout strings is insufficient.

Instead, test **checked use-site scalar projection** for the exact
resolved provider and one stable aggregate binding. It avoids the
whole argument copy, staging and direct call by asking for the value
of the only observed field; keep stock parameter/result width
normalization. Use the existing trusted ordinary field-emitter path
first, not raw invented offset loads. For validation, the new stock
source counterfactual actually removes three calls and retains the
field-width split (see `projection-report.json`). GCC -O3 already
achieves this output shape on the comparable C++ test through inlining
and dead aggregate elimination. Neither experiment is an automatic
Sylor transform or proves faster execution under load.

### Gate through the compiler, not just by naming a helper

* Use the already checked static call identity, actual winning generic
  provider/template and original `Node*` site, plus current live
  aggregate slot/final layout/width and signed i32 return. Initial cone:
  exact unqualified pinned std/list, one simple initialized local
  `ArrayList[T]`, no hidden coercion, no user shadowing/rebinding or
  side-effecting argument, no pointer/deref, repr-C/packed, dynamic or
  checked/foreign ABI edge. The concrete struct generated in
  `cg_inst_struct` sets origin to `<root>`, so a concrete name or
  synthetic origin is **not** the original provider proof.
* First leave all nominal specializations intact, including any possible
  address-taken, indirect, exported, debug or relocatable path. No
  label aliasing, pointer equality change, cross-mode cache entry
  sharing or lifetime-check bypass. Leave ordinary ownership/lifetime
  validation in force, then lower a value read, not a retained alias.
* At `ncodegen.syl:11699`, generics expand before label assignment;
  near 6502 call selection precedes copy/staging, and near 6610
  aggregate arguments are copied. Capturing the proof before the
  actual call body is desirable, but only removing the argument call
  in final codegen cannot itself save already incurred cloning.
  Only elide a clone in a separate experiment once every use is proven
  to project or an honest lazy stock fallback is available. It is
  incorrect to skip the only normal clone early and hope later
  safeguards never refuse it.
* Adversarial controls: same spelling under another provider, variant
  member/type width, effectful producer, mutable live binding, unknown
  call/target, surviving function value, mode with stricter ABI/guard,
  and safe high signed-width witnesses. Re-run a checked source
  workload that actually requests more than one generic reader. There
  is no generic ABI/address-identity promotion based on this one
  source-level counterfactual.

## Distinct reusable native research direction: return-field demand

Optimize the **producer** of an otherwise copied aggregate only for a
checked demand. The current real parser is a concrete case:
`Parser.cur_code(p)` calls `tk_code(cur(p).kind)` (parse.syl:38–40),
where `cur` asks `get[Token]` for a whole value, and the getter reads
`xs.data[i]` by value (std/list.syl:67). The `Token` includes a slice,
line/column and span data that a kind-only query never observes.
The fixed backend has callee-written aggregate return slots
(`ncodegen.syl:6691`), and copies nonliteral returned aggregates
(`:7420`). The actual parser source has 192 lexical `at_k(...)`
calls after stripping comments/strings, **not a profile**. `cur` itself
also serves full-token consumers, so its normal ABI must remain.

Smallest candidate: derive a private kind-only reader for that exact
producer chain, retaining the same `Token` element stride, current
cursor/binding, load width, use of the same safe buffer and evaluation
count. Only the `.kind` scalar is used by this consumer; do not return an
address, mutate the token, or read past its existing extent. Keep
`tk_code` stable: enum ordinals are not its externally observed debug
codes. Keep `adv` EOF sentinel/error and all diagnostics using whole
tokens intact; no hoisting across updates of the cursor or token buffer.
The design is demand-driven narrowing of aggregate **returns** rather
than generic body-merging or a name-specialized `len` shortcut. It is
intended to generalize to other nonescaping aggregate-return producers
with transparent effects and finite field demands.

Decisive first test: disassemble actual pinned emitted parser to see
whether aggregate return/copy traffic survives to begin with. If not,
stop here. If it does, compare an exact isolated projection against
ordinary same-source parser outputs using full origin/provenance
traces, valid varied corpora, empty/malformed/truncated inputs,
interpolation's nested copied parser, and unchanged formatter fallback.
Use a non-mutating full-value/selected-field oracle and a genuinely
distinct ordinary aggregate-return holdout before broadening. Compare
same emitted image where feasible for causal timing. This is a
source-backed proposal, **not a measured parser improvement**.
