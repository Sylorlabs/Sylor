# Focused scalar conditional move in Sylor's backend

Candidate source patch applied to a scratch copy of the exact backend at
`b287e04fe118595f577f877fae29f70bb87a8133`. It adds one register-only
64-bit conditional move for signed and equality predicates. The old
destination and new source both remain live, the result loses any known
constant, the flags are read but not written, and RBP writes disqualify
stack-frame register promotion. The encoder reports invalid registers
and predicates instead of emitting an unsigned default. Use its checked
entry point: the current convenience encoder can discard error counts.

```sh
bash replay.sh /path/to/Sylor /path/to/pinned/Sylor/zag-poc/znc
```

This compiles and calls the real Sylor register allocator, optimizer,
peephole stage, checked x86 encoder, and ELF writer. The emitted ELF checks
signed unequal and tied values, one noncanonical-to-i32 negative full-word
argument, and preservation of flags through an optimizer-foldable
arithmetic instruction. A separate probe refuses a bad register and an
unsigned condition without bytes. Removing only the CMOV flag dependency
allows the optimizer to fold a flag producer and makes the real ELF fail.

There is no CLI change or automatic instruction selection in this patch.
The next integration gate must match genuine closed and verified value
selection before slot planning, preserve stock full-word comparison
semantics unless width provenance is explicitly proved, reject shared,
untyped, effectful, or trapping branches, and report consumption only
after actual checked artifact emission. Ordinary unsupported cases
retain stock lowering.
