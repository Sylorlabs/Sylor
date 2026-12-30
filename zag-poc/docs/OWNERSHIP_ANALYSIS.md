# Checking ownership in Sylor 2027

A type check fixes an ordered list of declarations. Two declarations can
have the same spelling. The checker preserves the order and decides which
ones count at each use, including duplicate or conflicting contracts.
A table belongs to one program check and expires before that program can
change. The compiler never reuses proofs from another file revision.

## What the index proves

The declaration chains return possible matches in source order. Each use
still tests the exact spelling, declaration kind and any required arity.
The lookup for a generic base name indexes all legal nonempty underscore
splits and compares the complete candidate prefix. A full spelling and a
generic base may both be relevant to a borrow. That query merges two
ordered chains and visits a row shared by both chains once.

Each owned-return summary has two changing facts, the owned-return flag
and the parameter supplying a returned owner. An update visits every row
with that spelling, a query reads the first one. Each pass has the same
ordering and stop rule. If a pass changes neither fact on any row, the
next pass sees the same inputs and would repeat every result. Direct and
aggregate flow checks can therefore share the completed summary.

## Avoiding repeated proofs

When a function receives a parameter containing pointers, the checker can
sometimes prove that the function observes only pointer-free projections.
An argument can be forwarded through several calls. Repeated forwarding can
duplicate the same proof exponentially.

A query depends on the fixed declarations, the exact function name, the
parameter number and the current recursion depth. The first matching
function row uniquely identifies that name. The answer still depends on
all matching functions. Each recursive forwarding edge increases depth by
one, with a conservative failure after 64. The checker records an answer
only after completing the query. Replacing a repeated query with its
recorded answer preserves the depth limit, including failures on cycles.
No provisional answer is ever considered a proof.

The table is lazy. With 65 possible depths, each visible function and
parameter has at most 65 entries through normal queries. This bounds
the number of these proofs. Body traversal, type substitution and
other forms of analysis have their own costs.

## Reproduce

Run from the compiler directory on Apple Silicon.

```sh
ZNC="$PWD/archimedes-macos-arm64" bash tests/run_typed_lookup.sh
bash tests/run_sylor_2027.sh param_contracts resource_affine owner_exits
bash tests/typed_lookup/audit.sh
```

The first test checks unindexed and indexed decisions, unequal contracts,
depth-boundary cases, a cycle and repeated summary names in a shared
bucket. A 48-level graph with two calls at each level needs 49 completed
queries including its leaf. Repeating the root adds no entries.

The audit makes a private copy of the compiler source with the 2027
edition selected. The compiler still builds itself using the 2026
edition while the ownership migration proceeds. The audit accepts a
completed type-check rejection as a measurement. Its log reports the
exit code, count and distinct text. Distinct messages do not necessarily
correspond to distinct causes. A timeout, a crash or an inconsistent
error total fails the measurement.

Set `SYLOR_SOURCE` to a frozen `zag-poc` directory to compare the same
source between builds. Set `BASE_ZNC` to a second native compiler to also
compare every diagnostic byte in order, including repeated messages.
The optional `SYLOR_AUDIT_CPU` bounds each run in CPU seconds. Keep the
source and both compilers fixed for a comparison.

## Where ownership failed

An ownership diagnostic can carry an additional source location.

```text
error[E0204]: owned allocation escapes through uncontracted call `consume` (root `p`) in function main
  --> main.syl:6:9 (source span)
```

The location belongs to the relevant expression or statement in its own
module. Compact source can report the enclosing statement. A whole-function
error with no precise expression identifies the declaration and labels it
as a fallback. Compiler-generated nodes without a user location do not
invent a filename or line number. The lookup index is built on the first
ownership error. Clean checks skip it.

The frozen compiler at `1c18231` was audited with its manifest set to
edition 2027 in a scratch copy. Adding locations preserved all 11,857
original headers in order. The native I/O rules below removed 75 false
escapes. The read-only function proof removed 213 more. The combined
checker (`6a87b6eedf6a825b`) produced the same remaining 11,569 headers
in order, with 10,509 source spans and 1,060 labeled declarations. This
measures migration work on a fixed source tree. The compiler itself
still builds in its earlier edition.

```sh
ZNC="$PWD/archimedes" bash tests/run_ownership_locations.sh
ZNC="$PWD/archimedes" SYLOR_SOURCE=/path/to/frozen/zag-poc bash tests/typed_lookup/audit.sh
```

## Native string copies

The direct native `_zag_str_concat(a, b)` intrinsic reads both byte
slices synchronously and allocates its own result buffer. This holds
when either or both inputs are empty. A successful call creates a new
owner and leaves both input lifetimes unchanged. The borrow checker uses
this fact for a two-argument non-generic intrinsic call when the
declaration set contains no same-spelled function body. Ordinary functions,
including calls through local callbacks, use their own contracts.

Bind the result and release it with `_zag_str_free`, or return it to
transfer ownership. The edition 2027 ownership check verifies named
allocations. The optional analyzer covers discarded or nested unbound
string results with L0011 and L0012. `--analyze-strict` makes these findings
build errors.

```sh
ZNC="$PWD/archimedes-macos-arm64" bash tests/run_concat_ownership.sh
BASE_ZNC=/path/to/previous ZNC="$PWD/archimedes-macos-arm64" bash tests/run_numeric_runtime_embed.sh
```

## Native I/O inputs

On Apple Silicon, Linux AArch64, and Linux x86-64, `_zag_read_file`,
`_zag_write_file`, `_zag_write_exec`, and `_zag_file_exists` borrow their
input byte slices for the call. The native routines copy paths for the
system calls, use write payloads synchronously, and allocate separate
storage for a read result. `_zag_exec_cmd` copies its command before
launching the child process. The child receives the command through its
own address space. Both writes and command execution can therefore use
borrowed input from an owner that the caller later releases.

The checker requires a direct, nongeneric call and matching native extern
declarations with the exact arity and byte-slice signatures. An explicit
shared `@borrows` parameter can coexist with this rule. Body definitions,
local callbacks, foreign ABI declarations and targets with a different
runtime use their ordinary contracts. Input owners and successful read
results must still be released or transferred through the existing
ownership rules.

```sh
ZNC="$PWD/archimedes-macos-arm64" bash tests/run_native_io_borrow.sh
```

## Read-only leaf helpers

In edition 2027, the native ownership checker can infer a call-scoped
borrow for a directly called Sylor function that only observes its
arguments. For example, this helper reads both slices and returns a
scalar snapshot.

```syl
fn starts_with(value: []u8, prefix: []u8) bool {
    if (value.len < prefix.len) { return false; }
    return @strEq(value[0..prefix.len], prefix);
}
```

The checker inspects the whole body. It follows local aliases and
read-only field, pointer, and slice projections. Local scalar updates
and ordinary branches and loops are supported. Every index and slice
bound must also pass the proof. `@strEq` is allowed as a synchronous
byte comparison. Other calls, pointer results or pointer-to-integer
casts, writes through pointers, and stores outside the helper require
the existing explicit lifetime contracts.

The proof requires a scalar result on every normal exit. A return
inside a loop alone cannot establish this because the loop can have
zero iterations. The checker also needs a unique nongeneric native
declaration. Callback,
foreign, and potentially colliding generic symbols use their ordinary
ownership rules. The caller keeps ownership and must still release or
transfer it. The proof does not change how a returned borrow is tracked.

```sh
ZNC="$PWD/archimedes-macos-arm64" bash tests/run_leaf_nonretaining.sh
```

The numeric test compares native images across macOS ARM64, Linux
AArch64 and Linux x86-64, and executes the macOS outputs. The compiler
embeds the canonical `selfhost/native/numeric_rt.syl` at build time.
The posit/quire, saturating/fixed-point and residue blocks have distinct
selection gates. Applications can compile with the compiler executable
alone in a directory without those sources.
