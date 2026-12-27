# Ordered hysteresis: incremental finite-state summaries

This is a non-pixel, non-saturation-sum holdout for a future Zag contract
candidate. A sensor relay has two states. Each sample at or below 30 forces
low, each sample at or above 70 forces high, and the deadband holds the
previous state. After editing a sample, a query asks for **only** the final
relay state and *number* of changes, given an initial state. It does not ask
for the intermediate states, event positions, side effects or timestamps.

## Why the representation preserves the contract

For each span, keep two rows indexed by input state. A row stores the
outgoing state and change count. A leaf runs the original transition once
for each state. For chronological spans L then R, given input s:

    (t, c) = L[s]
    (u, d) = R[t]
    result[s] = (u, c + d)

If L and R describe their concrete spans, sequential replay has the same
boundary state t, and the change count partitions at that boundary.
Induction on the tree proves its root agrees with replay after any sequence
of point edits. Associativity follows from deterministic state composition
and exact count addition. Composition is *not* commutative: starting low,
[70, 30] ends low with two toggles, [30, 70] ends high with one.

The native prototype packs a row as 2*count+state. On a span of length n
the count is at most n, so the root at n=1024 fits in [0,2049]. Clear the
left result's low bit, select the right row by that bit, and add. The two
arrays are owned by the process, and client input cannot change tree storage
except through a range-checked edit. Negative or out-of-range initial
states are rejected. Threshold comparisons are signed, including INT64
extremes, with no arithmetic on samples. There are 10 ancestors per edit,
two rows per ancestor; setup and space are linear, query reads one root row,
and replay reads all 1024 samples. These are work bounds, not timings.

This is a standard ordered composition / segment tree representation, not
a novelty claim. The candidate could apply to other small deterministic
state machines with a bounded associative output accumulator, subject to
independent admission. A compiler must establish the finite state domain,
effect-free transition, invariant bounds, and exact observable projection
before substituting it. For example, [70,50] and [50,70] have the same
aggregate starting low but different event timing: this representation
cannot replace a callback or per-sample event log.

## Reproduce

From the repo root on Linux x86-64, run:

    python3 tests/hysteresis_summary_probe/check.py

Uses the checked-in ordinary CLI to compile hand-authored Zag with strict
analysis, not a rebuilt compiler or automatic selection by Freedom.
Optimized C++ uses the same tree, event bitset, and replay control. The independent
Python oracle exercises all 729 six-sample threshold/deadband traces across
the tree's root split and 384 deterministic edit batches, including signed
extremes, varying edit density, both starts, and all three replay/tree/bitset paths.
Each language matches 6,798 expected outputs. Malformed records are refused;
a separately compiled Zag mutation reversing child order fails the concrete
cross-boundary witness while its replay result remains correct.

No timing claim: this correctness harness shares I/O and maintains both
representations. Before choosing a default, independently time setup, edits
and queries over sparse, dense and query-free traces with identical replay
and tree variants in optimized C++. For this particular relay, another
candidate is an ordered set of non-deadband events: an edit changes only
its neighboring transitions, and the first/last forced states plus the
number of changes between forced states answer either initial-state query.
Compare that specialized candidate to the more general summary before
treating this tree as the performance winner.

## Specialized candidate: forced-event bitset

Sixteen presence words and sixteen high-state words record only positions
that force a state. A seventeenth index, the nonempty-word mask, tracks
which of the presence words have events. The final counter records changes
between adjacent forced events. The 34 words use 272 bytes, versus 32 KiB
for the two-row tree array, excluding raw samples and the other candidate's
storage. This is the representation size, not measured process memory.

Dropping an identity event leaves the state and count unchanged. Between
forced events the count increments iff their forced states differ. An edit
affects only the two incident edges or the bridge edge joining its nearest
forced neighbors. Subtract the old incident contribution and add the new
one. The query adds the edge from the incoming state to the first forced
event and returns the last forced event's state. If none remain, it returns
the incoming state and zero. Same-class edits need no bitset changes.

Predecessor/successor search looks first in the current word and then in
the nearest occupied word. No mask shifts by 64. Native Zag uses its
existing 64-bit leading/trailing-zero operations. The boundary suite
explicitly tests bits 0/63, 63/64 and 1023, and clears nonempty words.
A compiled mutant that forgets to clear occupancy is rejected.

Only identity and constant transitions qualify. A toggle maps both input
states differently and forces neither output, so the general two-row
composition can represent it, but the bitset must not be selected for it.
The current bitset is hand-authored for this known threshold partition:
no general admission checker, automatic compiler selection, or speed
claim is part of this checkpoint.
