# One label table and one initial displacement write
Run `bash replay.sh <pinned zag-poc> <new output directory> <CPU>`.

The earlier linked encoder kept separate signed state and output label
tables. It asked the stock encoder for a placeholder relative displacement,
overwrote that placeholder with the link, then patched the final distance.
This candidate derives the exact rel32 opcode cases from the fully pinned
x86 source, takes an explicit displacement, and leaves the baseline encoder
untouched. For a forward reference we emit the previous link *instead of*
a provisional displacement; for a known target we emit the final distance.
Every forward reference now needs exactly an initial write and a final patch.
The single table holds zero for unseen, a negative end offset for a pending
chain, or a positive offset plus one for a defined label. Once all references
are resolved, positive states are normalized in place into output offsets.
Slots are sized from all raw label fields, including those that are not
branch references, to match legacy extent.

The research dispatcher tries the new path only on executable buffers.
Valid legacy cases such as a duplicate definition, an undefined sparse
slot, or an external relocation can fall back to the unchanged encoder
after freeing the partial candidate. The probe also checks legacy diagnostic
counts and does not execute the EVEX holdouts. Malformed negative indices
and inputs beyond this experiment's table limit are refused without
invoking raw legacy list accesses. Object/driver mode and publicly visible
buffer capacities are not part of this result. No production default changed.

Two pinned real source programs plus a three-instruction exit fixture compare
text, labels, whole executable bytes and execution. The same host measures
stock, old ledger, prior linked, and this signed-table path, with a repeated
stock role as the A/A control. File I/O, setup, the oracle comparisons and
execution of emitted binaries are outside timed intervals. Counters and
dispatch within the timed route are included. Use the 24th ordered ratio of
30 paired observations, not a deployment confidence interval.

## Recorded pilot
AMD EPYC 9V74 CPU 2. 450 timing rows. The paired ratios to stock were
0.7303 for tiny, 0.5715 for strings and 0.5592 for patterns. The corresponding
upper ordered ratios (0.9256, 0.6964 and 0.7166) pass the 1.05 pilot floor.
The exact ELF/label outputs also matched the first linked implementation.
The 58 and 166 forward links on the two captured programs no longer each
write a provisional four-byte displacement before writing the link.

The fallback suite preserves the old relocation record, sparse-slot and
duplicate-label semantics and the stock doubled invalid-vector error count
even after a forward fixup was already staged. The expanded 18-byte EVEX
form is admitted, including across a forward branch with displacement +18.
These are narrow executable-domain results, not a full compiler or object
format integration.
