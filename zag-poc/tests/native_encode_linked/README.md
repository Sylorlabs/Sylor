# One x86 emission with in-band forward-label fixups

Run `bash replay.sh <pinned zag-poc> <new result directory> <CPU>`.
The old encoder emits everything twice. The earlier one-pass proposal emitted
once then kept a separate vector of all relative references and patched all
of them. This version instead:
- emits ordinary instructions once with the existing encoder;
- uses the known target directly for a backward or already resolved reference;
- keeps one state per label and temporarily stores the previous unresolved
  reference's end offset in the current unresolved four-byte displacement;
- walks that chain when the label is defined, replacing each link with its
  final displacement. It has no separate fixup vector or final fixup pass.

State zero means unseen, positive means defined at state minus one, and
negative links to the newest unresolved reference. Label zero at offset zero
is unambiguous. Offsets survive buffer growth. The links strictly decrease;
the resolver will not publish bytes with an unresolved link. Fixed near calls,
jumps, conditional branches and high-register RIP-relative LEA all use the
final four bytes for their displacement. Accepted record extents and bounded
record counts keep the offset math below signed 32-bit limits.

This is **an executable-only, strict research path**. It refuses duplicate or
missing labels, external relocations, oversized/negative labels and unknown
non-emitting opcodes instead of claiming equivalence for legacy malformed
inputs. The legal 18-byte expanding EVEX pseudo also refuses and is still
supported by the old encoder; that fixture is assembled only, not executed.
A broader integration would need a verified eligibility envelope or fallback
to stock on valid unsupported inputs. No public executable or object-mode
entry point is changed.

The timing harness uses the same measured program and pinned core for the
stock two-pass, old one-pass ledger, and new linked modes. The fourth role
repeats the exact stock mode as an A/A control. Twenty paired blocks per
fixture; setup, full equivalence checks, file work and execution of emitted
images are outside timing. Report the 16th paired ratio as a conservative
pilot statistic, not a confidence interval. The counters are part of the
measured path.

## Recorded pilot
AMD EPYC 9V74, CPU 2; all 240 timing rows are in paired.csv. Both captured
programs produced the exact stock text, label table and complete runnable
ELF, with unchanged runtime output. On strings, linked called the old
instruction emitter 669 times vs 1,420 stock, and resolved 58 forward links
vs 66 old ledger rewrites. On patterns it called the emitter 1,226 vs
2,684 times and patched 166 vs 188. The accepted instructions themselves
are emitted once, but forward displacement bytes can still be written
three times: provisional encoding, link, then final fixup.

The paired median linked/stock times were 0.611 on strings (stock and
linked medians 0.536 ms and 0.337 ms) and 0.569 on patterns (1.186 ms
and 0.654 ms). Upper ordered ratios were 0.751 and 0.697. The three-op
tiny exit fixture did not clear a 5% protection floor (1.328 upper
ordered ratio), and the byte-identical stock repeat was itself noisy
there. No default change or compiler-wide speedup is claimed.
