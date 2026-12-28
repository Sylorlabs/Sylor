# A slot extent cannot establish which binding the initializer reads

This is a positive source-language control on the current research head.
In the regression a freshly declared two-field struct swaps the values
from the older same-named struct. The current x86 path publishes or refreshes
the name before materializing the initializer, letting the first field write
change what the second read sees. Both declarations have the same size;
no mismatched aggregate shapes, raw pointers or undersized frames are needed.

The control implements the historical December 26 delayed-publication
approach on the current source. Reserve fresh stack storage, emit the
initializer with the previous name still visible, then publish the new
binding. Assignment, capture slots and parameter slot setup still use the
existing routes. This does not authorize slot reuse or eliminate the
pre-scan. The correction remains an opt-in research patch here.

Apply `lexical-control.patch` from repository root using
`git apply --unidiff-zero` and build the focused native compiler route
`selfhost/native/peephole_source_probe.zag` before/after with the pinned
checked-in seed and `--no-analyze --no-foreground-cache --no-zagd`.
Run `lexical_slot_trial.py BASE CANDIDATE --cpu 1`. The report records
both generated ELF digests and the downstream payload checks.

- The new source regression exits 1 on the original compiler and 0 on the
  control, including the nested shadow/restore and scalar initializer cases.
- All seven existing regressions preserved exit status and output. The
  focused parser/encoder and pixel compiler artifacts and their downstream
  129-byte and 371-byte payloads remained byte-identical.
- Some positive shadowing examples emit different frame layouts. This is
  expected because this experiment reserves distinct physical slots.
- Control driver SHA-256:
  `704310150bc93ea6205f55b909be67fb72a81c943adf97a44de7875840cec36d`.
  This is neither timing evidence nor a full CLI bootstrap.

Keep logical binding identity and physical reserved extent as independent
facts. A range that fits within the whole frame can still exceed its own
slot. Next, exercise that exact rejection in the slot-evidence checker and
track remaining legacy slot reuse separately from lexical declarations.
