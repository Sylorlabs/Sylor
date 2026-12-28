# Materialize only the selected tagged-union payload

This is a separate research experiment, not a shipped optimization. The
released representation must still implement the existing shallow value
snapshot: an aggregate arm capture must not alias the original union storage.

## What is verified now

The allocation-free ordinary-field view does not materialize throwaway
StructDecl ArrayList buffers. It does still load and store the entire 29-word
Node union once for every declaration inspected, before testing the tag.
This holds in the reduced diagnostic and the full same-binary view compiler;
the bodies match with only call/data relocations. Reproduce using the
[machine checks in the parent package](../README.md#native-check-allocations-versus-union-snapshots).

The full view helper starts at 0x525bd7 and ends before 0x5261a6, with
232-byte inline copies beginning at 0x525cef. Its only calls are two length
queries, two string comparisons, and the same existing cg_norm_type used by
the legacy path. The normalizer can still allocate for generic/pointer forms;
that is not the dummy-buffer cost. The source helper matches the result of a
read-only struct declaration view, not the desired generated code for a
borrowed AST tag test.

In the known ARM import prefix, 104 scanned nodes contain 102 function
declarations and 2 structs. The old leaf view materializes 29 words for every
node. A tag-then-selected-payload plan materializes 104 tag words plus 15
StructDecl payload words for each of the two structurally matched nodes
(including the wrong-named ArrayList). That is 3,016 vs 134 words per query.
This is a conservative model on the known prefix, not a measurement of memory
hierarchy traffic or time. Declarations shouldn't be rescanned either: use a
kind/nominal descriptor index as an independent arm.

## Initial candidate and refusals

Keep old frame reserve, legacy mode, and full-union behavior for checked or
sanitized compilation, unknown subject, unsupported target, unresolved
payloads/representation, grouped captured tags, and any uncertain case.

1. Evaluate the source exactly once using the existing address/access checks.
   Save its address and load a single tag before dispatch. Compare each arm's
   tag in original order, preserving duplicate cases, default, and no match.
2. On a matched single tag with a known payload type, copy only that payload
   into old snapshot scratch just before the first generated arm-body
   instruction. No capture means no payload copy. Scalar captures consume the
   same loaded scalar word as legacy. An aggregate capture points to the
   copied scratch payload, not to the source payload. Keep shallow copy (e.g.
   copy a string descriptor, not its bytes).
3. Verify both statement and expression routes independently, preserving
   expression result slot and defer cleanup. Never enter an arm or call user
   code between tag and selected-payload snapshot. Don't move bounds checking,
   source evaluation, or any other observable operation across dispatch.
4. Full-width usually matched captures are the no-materialization-benefit
   case: they still copy the same tag + payload, and any new overhead must be
   measured. Multi-tag same-type captures could eventually qualify after a
   proof that every tag has identical payload encoding and width, but leave
   them legacy at first.

In regular single-threaded source, tags and payload do not change between
dispatch and body in this sequence. Do not assume arbitrary mutable pointer
storage is frozen, do not borrow the capture, and do not use this as blanket
permission to drop reads for volatile/device/shared memory. Preserve existing
safety diagnostics. Prove/guard the intended semantics before enabling a new
mode under checked, repr(C), packed, or concurrent code.

## Real controls already exercised

- guard.syl: stock focused compiler formed verified AST-bridge x86 ELF
  4b890c433ae7355c028402cee43bdc9c4a8644d240062c4da7127c2ffe16af1a,
  exit 42. Checked-in znc check also accepted the exact source. A side-effecting
  subject proves evaluation once. Statement and expression aggregate
  captures preserve the old >2^32 field after mutation of original; protects
  native capture snapshot semantics. Also covers uncaptured wide arm, scalar
  capture, default, and grouped same-type tags for fallback.
- full-width.syl: x86 ELF
  a2070e343f27a236a3a867211d41db3ad376d153f62b23067736fcc97897b6e9,
  exit 42. 100 selected wide captures each actually read all 28 words. No
  copied-word reduction is possible via just selected-payload materialization.
- capture-snapshot.syl: old native
  snapshot confirmed both mutation directions, including i64 and string
  descriptor.
- Self-compiler workloads: parse_test is primary (8,803 ordinary field
  type scans); ARM encoder has known 104-node nominal prefix; real x86
  x86_test.syl is an independent compiler-backend holdout (592 such queries,
  already verified stock and site-memo equal, runtime prints 256 encoded
  bytes and exits 0); ARM optimizer is a held-out different workload.
  This switch experiment also applies to non-field Node matches used by
  parser and other frontends, not just the previous field trace.

Expected new emitted binaries should differ from baseline. Validate exact
observable behavior (including capture mutation and text contents), reduced
load/store sequence, minimal refused-case code identity per scoped mode, and
negative mutant (borrow source payload; guard must fail). Then measure with a
paired, zero-benefit protected floor.

A driver built by the old seed implements new lowering for outputs, but still
executes whatever union copies the old seed generated in the compiler itself.
Do not report compiler self-speed from a faster generated parser. Stronger
self-application needs an instrumented focused stage reproducibly emitted by
the candidate, or a later verified whole stage. The independent compiler-source
kind-index experiment removes repeated switch visits from the compiler's own
hot path without requiring it to compile itself before testing.
