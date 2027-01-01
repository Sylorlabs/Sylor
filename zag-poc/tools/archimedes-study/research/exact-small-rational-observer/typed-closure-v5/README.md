# V5 native stage1 correction after V4 independent review
Pinned recovered 768af7d; earlier V4 archive and receipt remain unchanged.
V5 source patch now modifies decimal flow and the frontend wrapper, and adds
one dependency-free shared native reserved-name classifier. The latter
preserves the exact existing zt_leaf_reserved predicate and prefix semantics.
The original typed public API remains an exact wrapper, while decimal flow
can reuse that predicate without importing the entire typed frontend into
focused native drivers. New code excludes every reserved user-function
declaration (including dormant collisions) and all non-whitelisted reserved
callee names before ordinary declaration identity checks. Names with native
dispatch interception cannot trick the proof into witnessing an unrelated
user body. Exact approved runtime edges remain explicit, and _zag_println
alone may accept numeric output. _zag_print / _zag_eprintln require
string-class arguments, matching actual x86 slice descriptor lowering.
V4's expression/lexical class restrictions, original arithmetic proof,
old wide-series behavior and existing safety/telemetry refusals are unchanged.

New compile-only controls deliberately probe same-spelling reserved declarations
and bad numeric output forms. NEVER run their artifacts: in the baseline some
can erroneously lower a numeric value as a slice/union descriptor or allocate/
free through a different native builtin. Compare compile status, no candidate
observer admission, and exact emitted fallback bytes where baseline compiles.
A baseline rejection is not positive gate evidence. Only safe-output.syl may
be executed: valid string print and eprintln plus ordinary direct internal
call while exact meter remains optimized. Existing V4 native regression suite
is retained unchanged; for V5 also rerun protected 2026 byte identities and
upstream rounding, typed, bounded, digit limit, focused native driver
compilations and eventually full compiler fixpoint before considering checkpoint.
Subsequent isolated native V5 stage1 and all named correctness gates passed. See receipts/STATUS.txt, gates.log and compile-only.log. The exact source-only receipt is preserved; no performance, default, fixedpoint or release claim. Only compile the synthetic negative controls; never execute any emitted malformed images.
