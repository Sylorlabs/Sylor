# Native analyzer diagnostics

The native analyzer reports advisory warnings by default. Pass
`--analyze-strict` to fail the check or build when warnings are emitted.
By default, analysis is scoped to the invoked module. Pass `--analyze-deps`
to include imported modules. Suppression comments apply in their own source
module.

Algebraic diagnostics such as E0101 point to the parsed expression. An exact
origin supplies its file, line, column, and a source excerpt. A projected
origin can supply its enclosing source line. A compiler-created expression
without an origin uses the enclosing declaration's location.

A0101 checks indexing that uses the counter of an inclusive while loop. For
example, `rows[h - 1]` can be proven safe for a one-based counter by a guard
that bounds the counter and establishes the slice's length. The same proof
can check a computed index, such as `grid[(h - 1) * 8 + h - 1]`. The analysis
checks a positive final increment, the ranges of its guard and index
expressions, the length of each slice, and whether writes or other effects
could invalidate the proof. Every supported arithmetic intermediate must fit
signed 32-bit range. This is a sufficient check for supported i32 and i64
expressions. An unproven raw pointer capacity, an escaping address, mutable
bounds, or a possible wrap keeps the warning.

Run `bash tests/run_analyzer_locations.sh` for native coverage of expression
origins, dependency scoping, guarded inclusive loops, and cases where the
warning must remain.
