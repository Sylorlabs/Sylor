# Fill in a native implementation from a two-state contract

This is an ahead-of-time continuation of the runtime admission experiment.
The input describes a closed transition table and observables, not a
function body. The tool generates a native executable that takes only edit
and query commands: it never reads a replacement table, an observation
selector, or a representation choice at runtime.

Example descriptor with a toggle and ranked observation:

    {"width":65,"rows":[[0,1],[0,2],[3,1],[3,2]],"observe":"rank","prefer":"prefer-events"}

Each row supplies packed atomic results keyed by initial state in order
0,1. A result is 2 × change count + final state. In this example ordered
symbol IDs mean identity, force low, force high, toggle. The width is fixed
per executable; symbol 0 must preserve state without a counted change.
Observation is aggregate, first, or rank. Preference is an experimental
build control, not part of the semantic contract. Omitting it keeps replay;
the build does not infer a performance winner.

From the repository root on Linux x86-64:

    python3 tests/hysteresis_summary_probe/aot.py spec.json -o relay
    python3 tests/hysteresis_summary_probe/aot_check.py

The driver normalizes the descriptor to immutable integers, invokes the
native Zag checker used by the prior experiment, then emits one selected
implementation from structured code templates. The same normalized widths,
ordered rows and observation shape are used for checking and lowering.
For example a rank query with a toggle emits the ordered two-row tree and
rank descent, not the compact event path. The admission checker and other
representation implementations are absent from the generated source.
Runtime still validates operation, state, symbol and index bounds; a rank
outside the observed range returns -1. This distinction is necessary:
compile-time table validity cannot make external input valid. Invalid
contracts leave no executable; the final artifact is published only after
successful compilation and never replaces an existing output.

Protocol: little-endian signed 64-bit words. A startup plan marker (0 replay,
1 event, 2 tree) is followed by zero or more query results. Commands are
four-word records. A stop record has opcode 0; an edit is (1, index, symbol,
0); a query is (2, rank, 0, initial state). Aggregate queries emit one
packed word; first/rank queries also emit a signed position. First ignores
the rank field. The first input record is a command, not a contract header.

Ten emitted native executables matched 7,420 outputs in total, checked against
both the native dynamic driver and independent chronological replay. Cases
include toggles, different symbol orderings with the same plan, fixed widths
from 1 through 1024, all three observations, out-of-range ranks, input
bounds, malformed tables and no overwrite. This is staged specialization
of pre-authored candidates, not automatic algorithm invention, a new
ordinary CLI feature, or a speed claim. The next performance experiment
needs matched C++ implementations of the same rank algorithm and fused
replay, with edit bursts protected rather than scored away.

For events that are independent of state changes, see [explicit event semantics](EXPLICIT-EVENTS.md).
