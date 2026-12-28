# Blank signed clamp body to checked native code

`contract.json` supplies a total signed i32 specification, not a function
body. It specifies `max(lo,min(x,hi))`, including inverted endpoints that
return `lo`. An offline bounded search constructs a comparison tree and
checks it with a separately constructed partition of all 13 weak orders.
Only strict signed comparisons and returning one of the three untouched
arguments are admitted; thus rank representatives preserve every permitted
branch and the equality of returned values, including ties.

Depth one has no solution in this grammar; the selected tree has worst
depth two, three static comparison sites, versus worst depth three for the
hand-written validity-first reference. This is a search over decision
trees, not proof of superior native performance or invention of clamp.

```sh
bash replay.sh /path/to/pinned/Sylor/zag-poc/znc
```

The seed must match the exact historical Linux pin in the receipt. The
ordinary CLI strict-checks the emitted Sylor and builds it without the
experimental transform flag. All 27 signed endpoint/midpoint triples
check full i32 values in the executable. Native view selects the direct
route, and every reported machine byte matches the mapped ELF entry point.
The independent C/C++ lowering control is in
`../native_signed_clamp_control`: those compilers use conditional moves
and fewer native instructions. The symbolic comparison reduction alone
does not pass any timing or performance-floor gate.

The forged unsigned or unbound trees, an inverted-endpoint counterexample,
a wrong width, a nonblank body, and a duplicated JSON key all stop before
source/working directory/ELF output. This is deliberately a single fixed
external contract shape; it does not add syntax or an automatic feature
to the ordinary Sylor compiler.
