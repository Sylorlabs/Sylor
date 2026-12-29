# Source-bound guarded copy selection

A small compiler research witness, not a CLI feature. The pinned real parser
only admits one ordinary root function with two byte-slice arguments, three
i32 arguments (two offsets and a count), a zero-initialized i32 counter, and
the exact two-statement forward loop. It checks resolved unit provenance
and refuses imports, an extra declaration, casts, non-unit advancement,
effects in the body, reversed stores, and other unproved shapes. Identifiers
are read from the AST, not matched to known names. The released tracked seed
also compiles the resulting whole fixture in strict mode with the **original
function bytes still present**. This is stock compiler + external scoped
dispatch, not a production AST rewrite. No annotation or heuristic substitutes
for a checked range.

The native dispatcher separately receives the live slice windows. Scoped
addition and containment checks ensure both byte intervals fit before the
copy and avoid signed address overflow; only disjoint intervals select the
existing compiler-owned unaligned copy routine. All other cases dispatch to
the exact original code. Zero/negative counts are unchanged; hypothetical
invalid extents are tested as selector-only negatives rather than executing
an out-of-bounds scalar body. The closed driver initializes one real owner
and derives both slices from it, so a different pointer or an exclusive
borrow mark is not used as an alias proof. Refusing overlapping windows is
essential: forward scalar copying can read newly written bytes, unlike an
overlap-safe snapshot copy. The independent oracle compares every byte in
the owner for both routes, not just the modified window.

Scope is Linux x86-64 historical seed and this exact private shape. The
gate runs snapshot source from a private working directory and the same
bytes are compiled afterward. It does not authenticate an arbitrary
untrusted source tree, compiler phase metadata or forged slice addresses.
Regular unsafe/sanitized/dynamic code, volatile/atomic behavior, other
widths and more general effects are outside scope. The existing ZIR bridge
does not model indexed stores as complete; use a post-strict-check immutable
AST authority tied to the precise owner and loop, revalidate before emitting
after generic expansion, or first represent checked stores in IR. No
performance, bootstrap, no-regression or release claim.

Replay with `bash replay.sh /path/to/pinned/Sylor/zag-poc /path/to/result.json`.

Verified 1,160 native scalar/gated pairs, all 512 bytes per observation.
The bulk route was selected in 646 valid disjoint cases. In 203 real
forward-overlap cases, a snapshot-copy model would change the result;
the native gate retained the original forward loop, and each output
matched the independent sequential oracle. There were 14 selector-only
geometry tests, three admitted source shapes, and 17 source refusals.
The chart is correctness only; these are not timing samples.
