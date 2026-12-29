# Machine-code observations from this replay
Astra independently inspected the built x86-64 instructions:

- GCC C17 matched membership uses two signed low-half multiplies, and the
  admitted ascending path still has two recomputation multiplies. Thus the
  matched source plan was not silently replaced with the reuse plan.
- On the wide-numerator excluded path, GCC uses the signed division's RDX
  remainder directly for the correction. In the strict Sylor ELF, IDIV at file
  offset 0x24de is followed by quotient spills and a multiply/subtract at
  0x2503/0x250b to calculate the remainder again. A single checked
  quotient-and-remainder lowering could reuse both hardware outputs.
- In the wide C17 lane there is one MULX per direction and one excluded-only
  unsigned DIV instruction. C++ may use MUL instead. This replaces the limb
  arithmetic, not the membership or terminal-status logic.
- The Sylor control calls the product helper inside membership and again for an
  admitted item. Reuse computes the product once and compares its limbs in place.

These are static observations, not a timing breakdown. The fixed-mode driver's
dispatch and differing hidden result-pointer register also matter in comparisons.
