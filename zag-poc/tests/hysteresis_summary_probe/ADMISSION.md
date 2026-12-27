# Admit a representation from a closed transition contract

The programmer supplies an alphabet of up to 16 symbols and two transitions
per symbol, for input states zero and one. No implementation of replay,
incremental updates or query handling is supplied in that contract. Rows
encode the resulting state and the observed number of changes for the
atomic transition. Symbol zero is the required identity used for unedited
positions. The closed table is copied into private storage, checked before
a plan marker is emitted, and cannot subsequently be changed by edits.
Only numeric, in-range symbol writes are admitted. This interface has no
callback, effects, pointers to caller memory, or implicit observations.

The native experimental driver checks each row: an atomic move keeps the
same state with count zero, or changes it with count one. The row never
has another state, negative count, or more than one change. These rules
apply to **leaves**, not summaries of multiple moves. The tree composes
both rows chronologically, indexing the right row using the left outgoing
state. Its packed count remains within the 1024-position bound. Unused,
identity-padded leaves contribute nothing.

| Contract and requested plan | Native path |
| --- | --- |
| No explicit preference (policy 0) | Replay |
| Aggregate-only; explicitly prefer bitset; every symbol identity or constant | Ordered event bitset |
| Aggregate-only; explicitly prefer bitset, but an allowed symbol toggles | General two-row tree |
| Aggregate-only; explicitly request tree | General two-row tree |
| Query exposes first or kth change, no explicit preference | Replay |
| Query exposes first or kth change, either experimental summary preference | General two-row tree |
| Invalid width, row, identity slot, policy, or observation declaration | No plan or output |

Effect-free atomic identity contributes zero; constant leaves force a state
and can use the ordered-event representation. A toggle must not be
mistaken for either. Two toggles have identity *endpoints* but contribute
two changes, which the full summary stores. The root row alone cannot recover an event position: an early
high then identity and identity then a late high can have equal aggregates.
The full tree can recover it without any added fields. For a one-based rank
k, first reject a rank outside [1, root count] with a result index of -1.
Then inspect the left child's row for the current incoming state. If k
fits in that count, descend left. Otherwise subtract the count, carry the
left outgoing state, and descend right. The two child sequences partition
events in chronological order; this invariant recurs until the selected
leaf, with at most ten child-row reads at a capacity of 1,024. Identity
padding cannot produce a position outside the logical width. First change
is rank 1. Replay can return the same aggregate and position in one pass.
The bitset still declines either position observer, even for a table
without toggles; no callback or arbitrary intermediate effect is admitted.

A native executable allocates only the chosen representation for the tape.
This is a **runtime admission experiment** for an explicit data-only
contract, not an analysis of arbitrary Zag source or a new CLI option. A
normal checked-in compiler builds the driver; the policy chooses from
pre-authored kernels, and requires opt-in to anything other than replay.
The table check does not prove hardware profitability. In particular it
does not promote the compact path on edit bursts; a future compiler
integration needs predeclared protected workloads and preserved performance
before letting a subsequent efficiency layer make a replacement.

Reproduce from the repo root on Linux x86-64:

    python3 tests/hysteresis_summary_probe/contract_check.py

Strict analysis and native execution matched 367,092 independent queries
over all four leaf maps, exhaustive length-six histories for each provided
alphabet, both input states, all three output projections, all three policy
settings, and 1/7/65/1024-position tapes. The test verifies the selected
plan and actual outputs, refuses malformed tables and operations, and
compiles a separate mutant that misadmits toggle. It reproduces 0/1
instead of 4/5 on the two-toggle witness. Another native mutant uses
the original state when descending right. Starting low on
[high, identity, low, high], that mutant puts the second change at index 3
instead of index 2, while still returning the correct final state and
total count. Tests include missing, zero, negative, huge, and valid ranks.
No new latency result is claimed. A matched optimized C++ tree descent
and fused replay should be measured before weighting this candidate.
