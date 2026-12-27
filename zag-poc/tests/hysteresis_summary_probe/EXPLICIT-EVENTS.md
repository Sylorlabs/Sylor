# A counted event does not have to change state

The earlier sensor contract counted only state changes. A different
workload is finding the kth delimiter outside marked spans in a stream of
editable tokens. Here a delimiter can count without changing parser state,
and an opening marker changes state without counting. The experiment is a
literal token grammar, not CSV validation: ordinary text is identity,
opening and closing markers force inside and outside, and only a newline
outside emits a boundary. This does not implement escaping, errors,
encoding, or EOF rules for actual CSV.

    {"width":65,"rows":[[0,1],[1,1],[0,0],[2,1]],"observe":"rank","prefer":"prefer-events","event":"explicit"}

Rows remain packed 2 × event + outgoing state, ordered by incoming state
0,1. Symbol zero must still be an uncounted identity. In default `change`
mode the native checker still rejects any row whose event does not match
the state change. In explicit mode either state may emit 0 or 1 events,
independently of its outgoing state. The tree's ordered transfer algebra,
count bound, and rank descent apply unchanged: at most one event per
leaf, counts add, and the right row depends on the outgoing left state.

The old compact implementation reconstructs counts from state changes.
For it to be legal, **every** row must both match the state-change formula
and be an identity or constant map, and the query must be aggregate-only.
An explicit event without a change is enough to refuse the bitset even
in a table with no toggles. Conversely explicit mode does not ban the
bitset when the entire table really obeys its stronger assumptions.
The residual lowerer also refuses the compact plan when those assumptions
are false. Runtime descriptor flags use the existing observation ID in
the bottom two bits and bit 2 for explicit events; value 3 in the
observation field and flags above 6 remain invalid. The generated binary
still receives only commands. No default plan changed.

Reproduce from repo root on Linux x86-64:

    python3 tests/hysteresis_summary_probe/contract_check.py
    python3 tests/hysteresis_summary_probe/aot_check.py
    python3 tests/hysteresis_summary_probe/event_check.py

Both runtime admission and AOT residuals match an independent character
scanner on 84,500 queries: all six-token words crossing tree splits,
both initial states, absent and invalid ranks, random edits, and width 65
or 1,024. A separate test checks all 16 atomic row pairs, including output
position, and compiles an intentionally unsafe checker. On a counted
no-op, that checker selects the bitset and drops the event; the real
checker routes to the tree and returns the correct count. Previous native
state-change and AOT suites also pass. No new latency claim or ordinary
compiler integration follows from this check.
