# Parser-gated affine range substitution witness
Run `bash replay.sh <pinned zag-poc> <evidence.json>`. The pinned parser resolves
the ordinary std import before checking byte equality for the entire imported
module (both layouts, all transitive helpers and their constants, no further
imports). Exact origins distinguish root relay and provider declarations.
The relay must directly return the provider call with the same five typed
formals in order and no extra code, annotations, effects, or generics.

The harness constructs one fixed root program and compiles it twice: stock
with the pinned provider unchanged, and the same root with only the relay
target changed and the previously verified one-division helper appended to the
provider in a fresh directory. Compile/execute not simulated. The effectful
arguments remain outside the relay; both versions must print exactly 1..5
before any output even for immediate invalid/empty requests. A wide-integer
oracle checks the whole returned tuple and an index-only consumer. Negative
fixtures include same-spelled shadowing, qualified import, another module with
identical bytes, duplicate declaration, and same-ABI provider edits.

The parser gate **is not sufficient for arbitrary source rewriting**: the
test driver additionally restricts generation to the one fixed root and one
fresh private snapshot. No typed symbol-table integration, automatic
selection, timing, or default switch. Next step: use the compiler's actual
symbol and type resolution when building the certificate; consume it against
the same immutable unit at lowering, not by re-reading filesystem paths.
