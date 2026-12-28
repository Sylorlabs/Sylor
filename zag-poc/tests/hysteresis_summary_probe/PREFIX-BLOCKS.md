# A ranked prefix-block candidate for the same explicit contract

The packed candidate supports all four two-state maps, including toggle,
and all independent per-state event bits. It is not the specialized relay
bitset. Supply `"prefer":"blocks"` to test it; default is still replay.
The native admission driver and AOT prototype both support candidate 3.
The emitted program only accepts bounded edits and queries, as before.

At each block of 64 positions keep four 64-bit input planes: two outgoing
state maps A/B and two event maps E0/E1. For each distance d in
1,2,4,8,16,32, derive X=A XOR B, L0=A<<d, and
L1=(B<<d) OR ((1<<d)-1). Set A'=A XOR (X AND L0) and
B'=A XOR (X AND L1), using the old A and X for both. This is a standard
doubling prefix scan over the ordered transition compositions: each step
doubles the length of known suffixes at every position. Missing earlier
positions are the identity. After six steps the two planes are inclusive
prefix outputs. Shift left once and insert the initial state to recover
the **incoming** bits used to select E0/E1 per position. Genuine event
positions can be independent of output state.

Each leaf caches both resulting event masks and the usual two transfer
rows. The logical tail and unused blocks are padded with the identity and
zero events. Edits cannot touch padding, so the highest output bit gives
the same final state as the last real token, and no tail-mask shift by 64
is needed in this layout. One edit changes one bit per input plane,
recomputes six prefix steps, then updates four ancestors. Same-row edits
do not recompute. A rank query carries state down the four-level tree and
then selects in the event mask using six binary subdivisions with bounded
population counts. No optional rank-select instruction is required.

At capacity 1,024 the representation uses 1,280 bytes (four input planes,
two event masks, and two row words per tree slot) versus 32 KiB for the
per-token tree, excluding raw tokens in both cases. These are allocated
payload sizes, not process memory, and work bounds are not timings.

    python3 tests/hysteresis_summary_probe/block_check.py

The strict native check compares 78,372 ranked results with a serial
oracle, and also exercises six separately compiled AOT widths,
all 16 atomic row pairs, boundary and tail edits, inclusive scan vectors,
dense and empty event masks, and invalid ranks. The separately compiled
outgoing-state mutant fails the single-token [3,1] witness: starting
outside, it loses the counted event as it moves to inside. That would
not be caught by checking only the final state.

Before promotion, time setup, edits and queries against fused replay,
the per-token tree, and optimized C++ running the same word-prefix
algorithm. Preserve the edit-burst floor; do not infer a win from storage
size or shallower inter-block depth. This implements existing prefix-scan
techniques in the experimental contract generator, not ordinary compiler
integration or a claim of algorithmic novelty.
