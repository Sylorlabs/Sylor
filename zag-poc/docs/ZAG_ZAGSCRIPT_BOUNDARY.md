# Sylor and SylorScript boundary

Sylor and SylorScript share a compiler, type system, IR, runtime contracts, and native backend, but they are different language profiles with different responsibilities.

## Sylor

Sylor is the strict systems language. Its source is explicit and compiler-visible: ownership, allocation, effects, capabilities, ABI/layout choices, error flow, and low-level operations belong in ordinary Sylor syntax or explicit libraries. The compiler must not silently inject SylorScript conveniences into a strict Sylor module.

Strict Sylor invariants:

- No implicit Script entry point or hidden `ScriptContext`.
- No Script-only syntax normalization or convenience prelude binding.
- No automatic Script JSON/map/interpolation adapter imports.
- No implicit bounded Script allocator policy.
- No Script `auto` markers or generated optimizer helpers unless an ordinary Sylor API explicitly requests them.
- Strict source remains byte-exact through Script CST/profile discovery when no Script profile is active.
- Low-level control stays available through explicit Sylor APIs and explicit unsafe/capability boundaries.

## SylorScript

SylorScript is the prototype profile. It removes routine ceremony while retaining a mechanically visible path into Sylor. It may infer types and ownership, bind a bounded convenience prelude, inject the hidden root Script context, normalize Python-shaped syntax, and lower bounded convenience forms such as interpolation, maps, JSON helpers, async task syntax, and `auto` optimization markers.

Those conveniences are compiler-owned transformations with bounded behavior and provenance. They must lower to ordinary typed operations before native code generation, and `view`/`expand` must expose what was inferred or inserted.

SylorScript invariants:

- Convenience defaults are bounded and fail closed.
- Hidden allocation is charged to `ScriptContext`; raw unaccounted root allocation is rejected.
- Generated helpers carry synthetic provenance and deterministic names.
- Promotion to strict Sylor is explicit and evidence-backed.
- A convenience that cannot be represented safely in strict Sylor must remain visible as an unresolved promotion blocker instead of being silently guessed.

## Shared core

The profiles intentionally share:

- lexer/parser foundations and stable source origins;
- static type checking and generic specialization;
- ownership/lifetime/effect analysis;
- typed IR and native backends;
- ABI/layout definitions;
- package and dependency identities;
- diagnostics and proof/evidence formats.

Sharing the core prevents a prototype-to-production rewrite. Keeping the profiles distinct prevents prototype convenience from weakening the strict language.

## Design rule for new features

Every new feature must answer four questions before it is accepted:

1. Is this a Sylor capability, a SylorScript convenience, or shared core machinery?
2. If it is SylorScript-only, what ordinary typed Sylor operations does it lower to?
3. What resource, ownership, effect, and failure bounds apply to the lowering?
4. What test proves the feature cannot activate accidentally in strict Sylor?

Features that cannot answer those questions do not belong in the language yet.
