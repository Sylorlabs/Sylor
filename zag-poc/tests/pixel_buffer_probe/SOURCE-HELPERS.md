# Recognize scalar Zag byte helpers, lower into native lanes

`python3 verify_helpers.py ../../znc` rebuilds the focused generator.
The generator uses Zag's real parser, matches a unique private edition-2026
function declaration, and proves a bounded expression tree before emitting
any code. The five scalar inputs include the three RGB-prefix expressions,
an unrelated formula with reordered inputs and subtraction, and identity.
Their returned values are individually exact under lane lifting.

Each admitted helper consists of one return of a value masked by decimal
255. The inner expression admits +, -, *, literals in 0..255 and
references to the helper's distinct by-value i64 parameters. There are
no calls, pointer or global reads, temporaries or effects. A conservative
absolute bound of 2^31−1 for every intermediate prevents signed overflow
even if an untyped subexpression is narrowed. Wrap in the generated
16-bit lanes is safe because only low eight bits are observed. Numeric
domain is enforced by the new ABI: all input pointers address byte planes.
This is not a replacement for the original i64 function at arbitrary
scalar call sites. Declared parameters can be unused, but a caller
still supplies a full valid plane for each of them.

The native harness compares every byte, includes all 65,536 input pairs
at every lane for each helper (the third input also varies), checks output
canaries, tests smaller arity with null unused ABI positions, and tests that
selection failures never write an output file. The comparison requires
runtime-qualified AVX2. No speed claim; each call is one 16-lane operation,
not the previous fused whole-buffer loop. Next feed a sequence of verified
helper plans into a fused region with proven strides, reading all old
channels before committing updates, and retain the scalar path otherwise.
