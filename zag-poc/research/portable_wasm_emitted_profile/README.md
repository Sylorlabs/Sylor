# Portable scalar Wasm emitted-profile experiment

This directory contains an inert source replacement recipe, not active compiler code, a native executable or a proven portable artifact. It targets the exact source at f71bcd45a38406af2ff69445f782d0a6041fd64f; each original literal anchor occurs once, and the recipe records the original and proposed content identities.

The current scalar package preparation already checks the source profile and emits Wasm through the shared WMod emitter. This proposed additional check observes its completed metadata before package publication: admitted declaration/export counts, defined symbol and body order, exact explicit public export order, logical body and type-index bounds, and zero imports, linear memory or emitter errors. It does one linear read without allocating. It observes body length as a scalar instead of creating an unnecessary resource-bearing list local. The native strict compiler has not admitted this proposal.

This is a defense-in-depth invariant, not evidence of a current escape, nor validation of emitted bytes or buffer safety. The emitted bytes have already been serialized at this point. Preserve the original source and all existing strict and ownership checks. Do not use no-analyze, a different unchecked compiler or a weaker package gate.

Acceptance requires strict compilation on the actual supported compiler hosts; unchanged positive output bytes between old and proposed preparation; real negative metadata fixtures that refuse package publication with cleanup intact; independent standards-conformant Wasm validation of actual emitted sections, types and bodies; and the same immutable neutral Wasm artifact executed by legitimate host runtimes on each claimed OS/CPU. Separately compare deterministic output produced by independently pinned compiler hosts. A receiving Wasm runtime is not a native Archimedes compiler or a universal OS loader. Windows native compilation, ternary hardware, binary signatures, native performance and recursive improvement are not established by this proposal.

No source activation, build, timing, platform execution or purity-gate changes were made for this checkpoint.
