# Matched interval-leaf timing (research scope)

A fixed bounded study of the already checked signed half-open interval
intersection. It does not benchmark a new Sylor CLI. The exact, previously
verified 515-byte stock helper from the ordinary seed is extracted from its
pinned ELF and linked without edits. Every decoded direct branch targets an
instruction within those same bytes; there are no calls or PC-relative data
references. The 57-byte selected research leaf is also linked byte-for-byte.
GCC C17 and C++20 compile the same independent reference at -O3 -march=native,
with identical output on this host. All four leaf targets start at 64-byte
alignment. A fifth stock A/A role calls **literally the same address**.

All modes use one shared timed loop, one indirect call site, the same ABI,
same scratch output sentinels, same checksum and same exact input data.
Independent per-record checks run for all roles and prove the return,
selected bounds, and untouched result on failure before timing; inactive
records are also called with null output for the untimed check. The timed
loop uses two writable output words for every call. Timers surround only the
same common call loop, including common loads, output initialization and
checksum, not startup/file I/O/setup. No zero-overhead or per-instruction
attribution is claimed.

## Captured result

AMD EPYC 9V74 CPU2, GCC 14.2; 2,097,152 calls per timed sample. 10 balanced
paired blocks and 5 roles per case (200 samples total), with fixed prereg
seed and order, in-process warmup, wall and thread CPU reported separately.
The outcome sequences are deterministic inputs, not hardware misprediction
counts; no PMU data is used.

| Protected case | Stock median thread ns/call | Selected median thread ns/call | Median paired selected / stock | Faster selected |
| --- | ---: | ---: | ---: | ---: |
| Predictable hit | 11.98 | 3.25 | .265 | 10/10 |
| Randomized selectors, always hit | 15.37 | 3.39 | .225 | 10/10 |
| Randomized invalid / empty / hit guards | 8.69 | 3.59 | .426 | 10/10 |
| Predictable endpoint touch | 9.70 | 3.21 | .319 | 10/10 |

Those pair medians imply **2.34×–4.45×** against the exact lifted stock helper
in this harness. This does not imply similar gains for a complete
application or a default/compiler pass. Pairing uses thread CPU for the
table above; both raw clocks are retained.

There is **no reliable advantage over optimized GCC** in this campaign.
Selected-vs-GCC C median paired thread ratios range .863–.977, and observed
ranges include 1 in every case. The byte-identical C/C++ targets have paired
medians .970–1.003. The same-stock-address A/A medians are .988–1.010 but
individual within-shape ratios reach .36 and 2.07; isolated close results are
not meaningful. These are descriptive data, not a general performance
floor, confidence-adjusted release gate or instruction/cycle attribution.
The exact host is identified because the previous independent stencil
comparison used a different CPU. Current GCC leaf layouts may differ from
the archive; the two GCC language modes here are byte-identical to each
other. The timed stock/selected bytes are identical to their earlier audits.

## Replay without timing

~~~sh
python3 -B review.py
python3 -B campaign.py "$PRIOR_INTERVAL_WORK" "$PRIOR_INTERVAL_PROBE" "$NEW_EXTERNAL_WORK" --cpu 2 --verify-only
~~~

The prior probe is the original interval-select source package; the prior
work is its external replay directory containing exact stock ELF and selected
object text. The preflight procedure in that package recreates those inputs
with the pinned ordinary seed. To actually measure once on a named CPU,
use a fresh output and omit --verify-only, or proceed once after a successful
preflight by adding --existing-verified. The shipped receipt is the original
single campaign, not synthesized or remeasured data. No binaries included,
no repository/default edits and no claim that the standard compiler consumes
this selection proof.
