# Checked signed compare/select networks

The research emitter searches up to three comparisons over three registers
that hold untouched signed i32 arguments. A comparator can select one
result, or split two values into their ordered pair using a scratch
register. The independent checker covers all 13 weak orders via 27
endpoint/middle triples, then emits only register moves, signed
comparisons, conditional moves, and a return. A wrong return binding and
a changed comparison operation must fail the checker before assembly. A
separate deliberately unsigned machine predicate fails a signed native witness.
No loads, stores, or computation from a nonselected arm are speculated.

```sh
python3 -B verify.py | cmp - observed.txt
```

Exact recorded disassembly is for GCC 14.2.0 on x86-64 Xeon 8573C,
`-O3 -march=native`. The generated functions and the two GCC front ends'
controls must match the native oracle for 33,111 signed triples per function.
Clamp selects in two comparisons and six static instructions, matching
the GCC scalar instruction count. The median network finds a 3-comparison
schedule with a dual-result compare; it uses 10 scalar instructions without
a branch. With the same schedule in C/C++, GCC emitted 11 instructions and
a branch; with the equivalent min/max formula, GCC emitted nine using
scalar lanes of its vector registers. No timing was measured, and fewer
comparisons do not prove faster code. No claim of algorithm novelty.

The generated emitter here is an external x86-64 System V witness, not code
already consumed by Sylor. The branch's exact historical Sylor seed control
is separate, in `../native_signed_clamp_control`. The current compiler has
no scalar conditional-move opcode; integrating this requires exact typed
source authority, a verified pure closed region, a checked encoder, and
preservation of condition flags and the old destination through native
optimization. Generic conditionals with effects, exceptions, or shared
condition uses stay on their existing route.
