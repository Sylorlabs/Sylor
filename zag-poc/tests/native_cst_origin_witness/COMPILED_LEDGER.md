# Ordinary parser ledger, not just extracted helpers

Two native drivers built from the pinned parser and the `parser_seam.py`
candidate executed the real `parse_compilation_unit_dir` and `parser_mark`,
with the same original sources, import roots and executable-relative
standard library resolution. Only actual parser instrumentation contributes
to the count. Across compiler optimizer, x86 instruction definitions and ELF
writer, a small ordinary module, two Script/Unicode cases, and a duplicate
identity control, every ordered origin record matched. The actual binary
search visits fell from 402,284 to 201,142 over 16,595 mark calls. The compiler files are inputs to the parser, not rebuilt.
There were 16,635 ledger rows: one Script fixture has 40 more rows
than marks; not every ledger row comes from this lookup pair.

The observer compares the full ordered row including module bytes, source
span, location, signed stable ID, exactness, AST node tag and node alias
partition. It replaces process-local pointer values only with first-seen
ordinals. An ordinary harmless `unsafe fn` is marked twice on the same AST
node, so seven rows must have exactly six ordinals; row numbers alone do
not pass. Different argv[0] paths change std fallback module names and
stable IDs on Script, so the replay holds argv[0] fixed rather than stripping
those fields. Receipt hashes are dependent on the spelling of the source
and import paths; numeric work counts can be compared across roots. Exact
row equality is checked before any hash is written.

The baseline returned from parsing full `selfhost/native/znc.syl` with
506,744 origin rows; a bounded verbose dump timed out before all rows
were emitted. No candidate parity at that scale, full AST equivalence,
timing, rebuilt compiler or default change is asserted. A buffered trace
or smaller closed verifier is the next distinct step, not more verbose runs.

Run `bash replay-ledger.sh /path/to/pinned/Sylor/zag-poc /path/to/receipt.json`.
