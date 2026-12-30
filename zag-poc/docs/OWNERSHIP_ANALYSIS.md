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

The numeric test compares native images across macOS ARM64, Linux
AArch64 and Linux x86-64, and executes the macOS outputs. The compiler
embeds the canonical `selfhost/native/numeric_rt.syl` at build time.
The posit/quire, saturating/fixed-point and residue blocks have distinct
selection gates. Applications can compile with the compiler executable
alone in a directory without those sources.
