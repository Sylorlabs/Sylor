# Exact decimal exponent coefficient transfer

Source anchor: 712fe20757804c4b9158c9bad3a111805fd211b1. This is a non-active research patch and source census, not an installed compiler change.

The actual exact decimal source path parses the input mantissa, reconstructs machine-generated decimal ASCII, frees the original value, then reparses that ASCII into numeric digits. For admitted canonical nonzero positive mantissas with a nonzero exponent shift, the second text parse is redundant. The proposed transfer constructs exactly the same canonical coefficient and scale using numeric digits directly. Existing capacity checks, grammar/refusal behavior, signed and zero fallbacks, allocation requests/order, explicit frees and allocation-failure fallback remain unchanged.

The pinned rounding source contains 74 literal occurrences, of which 56 are admitted by the source model; 18 zero or zero-shift occurrences retain the prior path. The conditional source-loop census is 49,520 to 26,240 visits (23,280 avoided). For 1000e-4098, the modeled loop count is 8194 to 2. These are source-derived work counts, not observed runtime measurements or a performance claim.

Before applying this candidate to the compiler: verify normal strict ownership and native build authority, exact original versus candidate decimal bytes/status/scale/sign plus allocation fault-ordinal behavior, actual official rounding/bounds/flow controls, and matched exact C17/C++20 comparisons. A stronger alternative exact representation is a separate control. Do not compare exact semantics as if estimated floating-point arithmetic were identical.

The current official research checkout purity gate remains held; no exception, projection, default change, native timing, release or self-improvement claim. Keep performance-first then efficiency-afterward protected metrics unchanged. Any later scratch-allocation elimination requires its own semantic and failure proof.
