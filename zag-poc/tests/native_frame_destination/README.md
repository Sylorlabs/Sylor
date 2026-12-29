# Frame identity for aggregate materialization

Pinned b287e04 x86 focused source-build, opt-in, not ordinary CLI dispatch.
Today the shared materializer converts even a known local frame address
into a runtime pointer, spills it, and reloads that pointer immediately
before each word store. That reload is necessary for unknown heap and
caller-provided destinations, not for a fixed frame displacement. This
experiment retains that identity: negative values remain genuine pointer
slots; a positive tagged displacement originates only from an admitted
fresh ordinary frame block. The unchanged recursive materializer emits a
direct RBP-relative qword store for the latter.

The proof verifies the same backend's actual struct/type/field lookup,
ordinary word layout, offsets and allocated span, bounded nested literals
and copied word/slice widths. It refuses ambiguity, unions, optional
layouts, C/packed/explicit alignment and unknown types. Anonymous
expression temporaries are fresh by allocation; named initializer
admission requires no previous local/global binding. Allocation of the
unused pointer slot and the initial frame LEA are deliberately retained
for this experiment: slot displacements remain identical and the current
register allocator's conservative addressability fence remains intact.
The final value address is unchanged. Calls and source reads retain
their exact order; no field caching or scalar replacement. The old
reload's RCX value is dead at the audited continuations; neither store
form defines flags. Checked/sanitized and v2 do not opt in; direct
ZIR and normal verified dispatch remain untested. The independent review
found a parse-only ambiguous layout case where the preliminary guard was
too permissive; the final rebuilt guard refuses it, preserving the
entire off-mode image and raw instruction stream. That fixture is
compile-only, never executed.

Run `bash replay.sh /path/to/pinned/zag-poc /path/to/new-scratch`.
The source-built driver records both raw AST instruction arrays and
selected records following register allocation, optimize and peephole.
It uses the checked-in seed only to compile that driver; this is not a
full bootstrap. The bounded preflight performs extra type/layout queries,
so no compile-time speed result is claimed.

## Exact evidence

The raw audit aligns complete off/on instruction arrays, permitting
only deletion of the destination-pointer spill after the retained LEA,
and replacement of the reload plus indirect store by the same
RBP-relative store. All other raw records (including source loads, calls,
labels, frame reservations and narrow stores) match. This is static
work, not a CPU-retirement measurement.

- Actual compiler function `zt_agg_path_append`, extracted unchanged:
  one spill and three destination reloads removed at its real append.
  1,024 append/reuse operations, 340 distinct nodes and 3,072 exact
  ordered oracle observations per mode. The separate prefix harness
  repeats 37,636 exact results.
- Actual Huffman construction: one spill and eight reloads removed
  (two independent allocated list headers, two scalar fields); exact
  native symbol/length tables, distinct buffers, unchanged input,
  allocator live-byte balance. Upstream full inflate smoke 14/14,
  including fixed blocks. Full decoder speed not measured here.
- Actual HTTP/1 upstream smoke: three 4-word materializer groups
  remove 3 spills and 12 reloads; clocked parser image has two such
  groups. Both header slices retain source addresses and ordered bytes,
  and all parsed fields are closed; no socket or network used.
- Nested effect witness preserves reversed spelling order trace 3456,
  value 554433, and both local and temporary destinations
  (2 spills/10 reloads removed). Same-scope rebound local's old alias
  sees the updated value: only the first initializer is admitted.
  Upstream aggregate parameter copy, recursion, unions and width/layout
  controls all preserve exact outcomes. Packed/optional/union/heap/sret
  combined refusal is byte-identical; checked and sanitized are
  byte-identical. The ambiguous malformed source is built only to
  verify identical emitted records, never executed.

## Timing (not a default gate)

CPU0, same source and focused driver, 19 randomized three-role blocks
(off/on/off-repeat), 342 measured and 36 warmups, every process verified
against exact ordered headers or table oracle. Clocked HTTP
parse+close and Huffman build+free include routine allocation,
cleanup, two timestamps, lightweight status/size checks; input setup
and full output serialization/verification are outside the timing.
The 32-header case on/off median paired 0.846 [0.701,0.986] (16/19);
same-route interval [0.771,1.372] overlaps. Smaller HTTP and all Huffman
cases are inconclusive. These data do not establish performance
noninferiority on all cases, a full compiler speedup, or a C/C++ win.
No C/C++ comparison is claimed for a different algorithm.

Next architectural step: carry per-function frame-region identity and
physical spans from allocation into register allocation. Audit actual
memory access widths and addressability at the region level so an
addressable aggregate need not exclude unrelated scalar slots. Do not
remove the old LEA fence until region authority and complete fallback
are established.
