# Proof-bound signed interval intersection (native research)

A signed half-open clipping primitive representative of the endpoint-selection
part of UI clip/intersection workloads, not a rewrite of any Kintsura
function. Inputs are **already computed** signed 64-bit endpoints, so no
origin-plus-width arithmetic, floating-point equality or wrapping assumption
is involved. Inverted A or B gives its own failure (A wins if both invert).
Touching or zero-width intervals are empty. Only actual overlap writes two
int64 values. A hit requires two writable, adjacent words; a miss may use
a null destination and must never dereference it. No memory is read or
written by the compare/select region.

The stock branch/candidate are intentionally narrow: the checker recognizes
one entire type- and token-bound source shape, allowing ordinary trivia.
It separately proves the guarded result over all 75 normalized signed
weak orders, including ties, then emits a native x86-64 SysV leaf. The
proof uses compare/return/select over source operands with no overflow or
new potential trap; as printed, CMOV sources are registers, not memory.
The two stores stay behind validation and strict nonempty checks. Unbound
scope changes (including a call, side-effecting arm, absent write guard,
different signedness, or division) are refused. A reversed error order
loses on a concrete order representative. This generator does **not**
install a CLI compiler pass or accept arbitrary effect-free code.

## Evidence

Four routes matched **170,568 exact result triples**: actual stock ordinary
Sylor, emitted scratch leaf, and same-code GCC C17 and C++20 controls.
That is 42,642 inputs per route, including 17,810 cases with a null
destination that must not be touched, full signed limits, ties, reversed
intervals, and mixed values from a variable input file. Each output triple
also verifies untouched sentinel words on failure with valid output storage.
The target object uses the real native calling convention; no timings.

* Stock b287e04, verified AST bridge: matched the full 5,489-byte native
  view stream to the actual ELF at entry; audited the 515-byte helper
  reached by the caller. It has 106 static selected forms, including five
  signed compares, five materialized conditions, five follow-up tests
  and five conditional jumps, plus stack accesses. Static forms are not
  counts of paths actually executed.
* The selected research leaf is 57 bytes. The same five operand compares
  consume flags directly: two register CMOVs and three safety/result
  branches, no general stack frame and two guarded qword stores.
* Optimized GCC 14.2 C17 and C++20 emit byte-identical 70-byte functions
  on this named target, including padding. They already use register
  CMOVs; on success GCC packs both endpoints into one 16-byte store.
  Our smaller raw helper is not evidence of greater throughput and still
  uses two stores. Reusing compare/selection facts closes a structural
  compiler gap, not a new advantage over these optimized compilers.

The clipped shape is similar to ordinary integer endpoint selection in
Kintsura's pinned kit/kit.syl (ui_clip), but that function's width
arithmetic, empty semantics, caller mutation and drawing apply call are
out of scope and were not run, copied into this test, or changed.

## Reproduce

~~~sh
python3 -B probe.py "$PIN" "$NEW_EXTERNAL_WORK" --cpu 2 > replay.json
cmp evidence.json replay.json
python3 -B machine.py "$NEW_EXTERNAL_WORK" > machine-replay.json
cmp machine.json machine-replay.json
~~~

Pinned Sylor b287e04 and unchanged standard runtime, Linux x86-64 native
seed. GCC 14.2 and host ISA for exact machine-byte replay. The C driver is
separate so GCC evaluates dynamic ABI-bound inputs, with identical
-O3 -march=native flags for both language modes and no forced inline
annotations. Binaries and logged assembly stay in the external scratch
directory. No bootstrap, timings, default change, or publication.
