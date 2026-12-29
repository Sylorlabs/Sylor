# Where indexed-range time goes
`bash replay.sh <pinned zag-poc> <new output directory> <CPU>` builds pinned
Sylor and GCC C17/C++20 controls. Three C/C++ lanes share one translation unit:

- Matched: same two 32-bit limbs, membership probe, recomputed member product,
  signed one-division quotient with correction on wide numerators.
- Reuse: once membership is known and k < cap, min(k, cap) is k. Keep the
  already computed product to construct the answer instead of multiplying
  again. Sylor exposes the same rewrite in the same executable as its control.
- Wide: use a full unsigned multiply for membership and native unsigned
  division of distance minus one only for excluded probes. This is a better
  machine-width representation, not the same limb implementation.

All eight binaries/modes complete the same integer oracle cases. Timing uses
warm thread CPU time per query on a pinned core, 24 paired blocks with rotating order,
131,072 queries per row with result consumed on every iteration. CLI parsing,
process startup, and warmup are outside the measured interval. Four entries
per lane are median milliseconds per query, median paired ratio to original
Sylor limbs, number of pairs below original Sylor, and 19th of 24 paired
ratios. Comparisons include the harness loops and return conventions, not
isolated instruction latency; Sylor dispatches a fixed mode within its loop
and forwards the three-word result through a wrapper,
whereas the C/C++ drivers call an externally compiled function (no LTO).
All results occupy three eight-byte slots. Separate C and C++ outputs are not
assumed to be byte-identical.

Replay writes raw timing rows, summary JSON and separately disassemblable
ELFs. No auto-selection, new default, self-host or full compiler claim.

## Recorded run
AMD EPYC 9V74, logical CPU 2, GCC/G++ 14.2.0, checked-in Sylor seed.
46,368 full tuple checks and 1,920 timed rows. On deep admitted queries,
Sylor's reuse lane cut median time from 207.5 ns to 154.6 ns, but won only
15 of 24 pairs; on long excluded queries it had a 1.060 median paired ratio
and 1.529 at the 19th order statistic. No promotion under the performance floor.
The strict Sylor probe SHA-256 was
`aed9732ddc9785071126e8864386e1c71c67b64a8a69c415ea63a41ba9029a98`.
See CODEGEN.md for actual emitted work that survives the algorithmic match.
