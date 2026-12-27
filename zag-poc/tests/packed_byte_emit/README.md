# Zag-native byte packing experiment (x86-64 Linux)

Run `tests/packed_byte_emit/run.sh` from the Zag project root. It builds
a focused Zag encoder with the checked-in seed. The Zag encoder emits
four leaf functions; GNU as independently assembles reference bytes for
each one. A separate C harness runs the actual Zag-emitted bytes only
after its runtime AVX2 check. It compares all 65,536 input pairs in every
lane for add, subtract, multiply, and `(a*b+a-b)*b`: 4,194,304 exact
byte results. Guard pages put each input plane, mask, and output directly
against inaccessible memory, so an accidental 32-byte plane access
fails. Invalid op, invalid register and scratch alias tests must emit
nothing for the rejected instruction. No performance is measured here.

Widen 16 bytes to 16 word lanes; do wrapping word arithmetic; retain only
the low eight bits; pack the low and high halves in source order. Taking
the low byte commutes with +, -, and * even if the word arithmetic wraps.
Comparisons, division and saturation are not covered by that rule.
Mask words before the saturating pack; unmasked high bits must not turn
ordinary modulo arithmetic into a clamp. The register inputs, exact
16-byte footprints, and scratch requirements are explicit. The support
routines reject register numbers outside 0..15 for these VEX forms even
when the more general physical-register predicate admits them.

This experiment is not wired into ordinary compilation. A region
recognizer still has to establish lane independence, a legal target,
a safe full-block bound, exact low-bit semantics, and a scalar tail.
An unrecognized effect, or one observing a discarded bit, should keep
the scalar path unless its own proof applies.
