# Native parser witness for a caller-demanded return field

`bash replay.sh /path/to/pinned/sylor/zag-poc /new/output-dir`

The pinned Sylor parser admits a closed three-declaration unit: one private
ordinary struct with three distinct i64 fields, one private producer with a
single literal return, and one private caller that binds the producer result
and immediately returns exactly one field. The test compiles both the exact
original and a separate generated scalar function with the pinned strict CLI.
There is no normal compiler hook or library replacement.

The gate enumerates the initializer list, checks its fields are complete and
unique by resolved name in this closed unit, and recursively proves every
expression total over its typed input using only i64 parameter occurrences,
short decimal constants, and bitwise AND/OR/XOR. It emits the selected
expression from the parsed nodes; it does not merely trust a matching
function name or use text search for use sites. The allowed direct call has
one already-bound scalar argument and adds no argument effects. There is no
change to caller-owned output, returned-resource lifetime, public ABI, or
observable evaluation order in the admitted grammar. Effectful, trapping,
resource-owning, aliased, escaping, polymorphic, multi-use, and unknown shapes
are rejected, not silently erased.

Exact root origin and shape checking are not general symbol resolution.
The pinned backend handles intrinsic spellings before ordinary symbol
lookup. The grammar also excludes pseudo-literal and closure-like binders
conservatively; the tested bound local slots take precedence over those cases.
Consequently the prototype confines functions, types and value binders to
isolated namespaces, with negative controls for `popcount`, `main`,
`true`, `null` and `__clos_0`. A real implementation must bind the
backend-resolved declaration/generation, not enforce a special spelling
on programmers. The parser may reject malformed inputs before the gate.

Four admitted source variants cover every field position (initializer order
differs from declaration order), renaming and a nested expression.
A runtime zero-divisor control proves an unobserved field can still panic
before the requested field is returned; the gate rejects it. Source fixtures
and independently computed values include i64 minimum/maximum. No timing,
compiler policy or C/C++ claim.

Verified 640 native original/projected comparisons across four source variants.
The gate/parser rejected all 24 unsupported cases; native zero-divisor
control reproduced exit 134 with `panic: division by zero`, while its nonzero
control returned the expected chosen field.
