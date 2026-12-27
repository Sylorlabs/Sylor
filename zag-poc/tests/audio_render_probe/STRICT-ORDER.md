# Preserve phase and rounding before attempting packed sine

Run `python3 verify_order.py`. Two native C++ controls with the same
x87 sine instruction and strict binary64 arithmetic produce exactly
the same 540,507 output samples byte for byte: sequential rendering
and groups of four with the original consecutive phase additions.
This validates the phase-construction method for this protected
workload. It is not vector sine, a change to Zag's backend, or a
timing result.

Two tempting substitutions do not even preserve the current tolerance
(absolute output error below 2e-15) on the identical phase stimuli:

- Substituting index × increment for repeated binary64 phase sums:
  533,998 samples fail, maximum error 3.90e-10.
- Reducing with a single rounded pi/2 constant before otherwise
  accurate local sine/cosine: 336,759 fail on this libm reference,
  maximum error 1.04e-13.

The existing same-FSIN C++ machine code still bridges from XMM via
memory to x87 and rounds the result back to binary64 before gain.
Treat the bridge and rounding seam as part of the exact comparison,
not proof all stack operations could be removed. Keep a bit-parity
test for exact lowering; any future bounded-error alternative needs
a separate contract, reference and performance decision.
