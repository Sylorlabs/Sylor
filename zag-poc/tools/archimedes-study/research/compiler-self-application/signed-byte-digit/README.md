# Signed radix-byte digit decomposition — compiler self-application research

This is a source-only mathematical checkpoint, not a compiler patch or benchmark. It refers to exact research parent [72bfa2f](https://github.com/Sylorlabs/Sylor/commit/72bfa2f7c3bdd6759f2072ab85bd284db43c3e21). Run the exact primary model with a BigInt-capable JavaScript runtime, for example:

```sh
node signed-byte-digit.js
```

The original hosted run retained **100,618** distinct signed 64-bit values; all one-step identities and **804,944** width-prefix byte/extraction/reconstruction checks agreed. The three invalid shortcuts in its output were detected. See [receipt.json](receipt.json) for the exact output fields, source blobs and independent review scope.

## Why this source matters

The native x86 encoder's `emit_le` and ELF writer's `elf_emit_le` both use a signed i64 value, extract the low byte as `b=x & 255`, then update `x=(x-b)/256`. These are actual native emitter functions, unlike a synthetic numeric loop or the separate Wasm-only emitter. Their source-level identity does not establish their dynamic frequency or emitted instruction count. The current selfhost module is edition 2026; the current edition-2027 u64/usize unsigned lowering cannot be presumed to apply to it.

For signed64 `x`, Euclidean division by 256 gives `x=256q+r`, where `0<=r<256` and `q=floor(x/256)`. In the two's-complement representation, `r=x&255`. The signed64 minimum is a multiple of 256, so `x-r` is never below MIN and never above x or MAX. It is an exact multiple of 256; its truncating signed division therefore equals q, also the arithmetic right shift by 8. Iterating preserves the sign-carry and exact low bytes; the width-w output reconstructs the original value modulo 2^(8w).

A separate reviewer accepted the mathematics only, exhaustively checking all 65,536 signed16 values at eight radix powers (524,288 independent Euclidean identities, including 262,144 negative cases). That review is recorded as an aggregate receipt, not represented by the included primary model's code.

## Narrow future proof

Only the exact, versioned same primitive integer value and power-of-two mask/radix can enter this fact. Preserve source operand evaluation order, type/width semantics as actually implemented, byte writes and all externally observable effects; do not duplicate or reorder calls/loads or infer equivalence across alias/version effects. In particular, ordinary signed division of an unaligned negative value, a different low-bit mask, or a non-power-of-two radix is not interchangeable with arithmetic shift. Check signed minimum and maximum explicitly.

Before suggesting a compiler transform, verify actual ordinary edition-2026 and edition-2027 semantic and machine-code output with the current compiler; original source may already be optimized by another qualified path. Compare exact emitted bytes/relocation and little-endian prefixes across all widths and signed extrema. Use the same-source normal ELF/x86 encoder and representative compiler self-build artifacts with an independent byte oracle, malformed/refused fixtures and protected output checks. Do not assert an instruction count or timing improvement from the mathematical proof. No default or production changes are included.
