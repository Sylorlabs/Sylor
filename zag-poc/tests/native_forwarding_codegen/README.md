# Source-built result-destination forwarding
This research replay combines the pinned parser, native AST bridge, x86
encoder and ELF writer. It runs one source-built focused driver with the
experiment off and on for the same frozen fixture. No ELF bytes are edited
after code generation. Run `bash replay.sh <pinned zag-poc> <evidence.json>`.

The experimental return lowering requests the saved result destination at
two closed, known fixture seams: the range harness's `role` returning
`range_item_one_div`, and `forward_utf` returning the standard-library
`utf8_decode_error`. Ordinary call lowering remains the default for every
subexpression. At the real direct call site, *after* eager argument
evaluation and placement, the compiler may load the destination into R10
instead of allocating a temporary result. The caller skips the copy only
if call lowering reports that it consumed the request. There is never a
second evaluation on refusal. The return stack payload is still popped and
the existing epilogue still reloads the outer result pointer. Skipping the
temporary can change later frame offsets; this is not a fixed-layout timing
experiment.

The replay builds the driver from a pinned Git archive, constructs only
checked-in source roots and explicit negative variants, and uses the pinned
provider bytes. The names in the experimental branch are fixture selectors,
not independent type/symbol proofs. **Do not run this focused driver with
`on` on arbitrary inputs.** General admission still needs authenticated
direct binding and exact aggregate identity, a complete callee-write proof,
and a destination/cleanup lifetime proof. The prior alias falsifier
demonstrates why size equality alone is unsound. No changes are made to
normal CLI code, default selection or production self-host.

The emitted images gained exactly one saved-pointer R10 load per admitted
fixture. A nested UTF‑8 call to the very same producer retains its own
temporary: the destination request belongs only to the terminal outer call.
Both the non-terminal call and the different owner emitted byte-identical
images with the experiment off/on. 1,926 exact range checks, 640 ordered
UTF‑8 result checks and 160 ordered trap checks passed. No timing or
compiler-wide bootstrap was attempted.
