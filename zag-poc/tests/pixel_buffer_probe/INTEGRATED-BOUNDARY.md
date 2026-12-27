# Fixture dispatch with a real source-matched scalar fallback

The earlier benchmark's C++ scalar fallback used the original formulas.
That was fine for timing unchanged source, but is wrong if a helper
changes. This experiment compiles the **actual** supplied Zag program
with the focused scalar driver and sends it every unqualified input:
held mode (including its clamp and division), a short buffer, a declined
CPU, a refused proof, or a caller that differs from the fixture. For a
valid packed prefix of a longer buffer, it runs that same scalar
executable on the final 0–15 pixels and combines the four exact planes.
The C++ adapter is compiled baseline x86-64 and in prefix-only mode;
it may decline, but cannot silently run the old scalar formulas.

The caller gate is deliberately narrow. It compares the entire file
byte for byte to a locked fixture, except the three one-line helper
return expressions, which still require the real AST proof. It pins
the two local standard-library source dependencies and rejects other
source directories. This is a closed, trusted checkout fixture and not a
general AST recognizer. It refuses even harmless caller formatting
changes; do not use this wrapper as a release feature. In a real compiler
selector, replace the exact fixture with binding/ownership/loop proofs.

Build `selfhost/native/packed_pixel_probe.zag` with the checked-in seed
as for `run_whole_packed.sh`, and use the already established focused
scalar source driver described in README.md. Then from this directory:
`python3 verify_integrated_boundary.py SCALAR_FOCUSED_DRIVER PACKED_EMITTER`.

The bridge pays separate process and file I/O costs and is only for
correctness validation. It is not used for benchmark timing or normal
Zag command-line execution.

On the qualified x86-64 runner, the bridge passed 240 native differential
cases across five source variants, six sizes (including 15/16/17, 65
and 257), four round counts, and both observer states. The edited
17-pixel input took the mixed route and matched the edited scalar
program on all pixels, including tail index 16. The held witness and
forced no-vector witness used only that scalar program. The swapped
and sequential caller edits were refused by the caller gate, and a
non-ring division was refused by the existing AST proof. A mismatched
standard-library fingerprint also refused admission. The binary's
runtime AVX2 check was used on available hardware; forced fallback
is not evidence from a separate non-AVX2 host.
