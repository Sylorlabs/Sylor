# Read-only CSV cells by ownership class

This research candidate consumes the **same complete returned table**, not a
single field. The stock path calls the actual pinned bounded Sylor CSV parser.
The candidate derives its bounded parser from that exact source, replacing
the unquoted field materialization with a borrowed slice into the input.
A distinct cell type pairs bytes with an ownership bit; quoted fields still
use the real quoted decoder and own its buffer, and the new destructor frees
exactly those buffers. All rows, columns, byte lengths, bytes and success/error
status are observed before either table or input is freed. Partial rows/cells
on failure remain observable and are verified, not dropped.

This corresponds to a private, read-only table with a proof that input lives
unchanged through its final observer. It is **not** a drop-in replacement for
an independently mutable/retained CSV table, an allocator-observing caller,
or an unproven lifetime. In the exact native harness, ownership is retained
by main: input is read once, not written or shared, the view table is
observed and destroyed inside its branch, and only then is the input
released. The view structs and helper do not establish this as a normal
Sylor language guarantee. The seed's strict build checks the test's
acceptance and outputs, not a general borrow/lifetime certificate. The
compiled mutation discriminator is C++ only, not a Sylor ownership-checker
negative. The owned path retains the original snapshot even
after input changes; the view path deliberately does not. Allocation failure
behavior can also differ. No default, compiler pass, library or Git branch
was changed by the experiment.

## Results

* One ordinary strict x86-64 ELF emitted by the pinned b287e04 2026 seed
  runs both Sylor paths. The native results matched an independent
  byte-table oracle on 184 executions (92 inputs × 2), including opaque
  bytes (NUL and FF), CRLF, bare CR, trailing empty, doubled/unclosed or
  trailing-junk quotes, and exact/first-over limits. Both complete and
  partially built tables are compared byte-for-byte.
* On 192 fully observed 64-byte unquoted cells, the source-derived view
  avoids **192 field payload allocations and 12,288 copied bytes**.
  With half of the cells quoted, it avoids **96 and 6,144** respectively.
  Existing quoted materialization and table/row allocation remain.
  Those are source-path operations, not measured malloc calls, RSS,
  hardware instructions or elapsed time. Candidate cells add one qword
  ownership slot; this does not establish a memory benefit for tiny or
  heavily quoted inputs. Both paths have the same delimiter/validation work.
* A small C++ GCC 14.2 experiment uses actual libstdc++ strings and
  string_views with a fully observed nested table, using unquoted data
  only. Its 16 untimed executions include a mutation control, proving
  which lifetime restriction is needed. Post-LTO GIMPLE for the owning
  64-byte field retains operator new(length+1) and payload memcpy
  (optimized dump lines 1619 and 1645 on that toolchain), not just table
  storage. The view branch records pointer and length (lines 1112–1113
  for the in-capacity branch); it can still allocate vector storage.
  GCC retains its existing short-string optimization. This is an
  ownership control, not a claim about optimized C++ versus Sylor speed.

## Reproduce outside the checkout

Run from this directory with an existing clean pinned Sylor checkout:

~~~sh
python3 -B build.py "$PIN" "$NEW_NATIVE_WORK" --cpu 2
python3 -B verify.py "$PIN" "$NEW_NATIVE_WORK" --cpu 2
g++ -O3 -march=native -flto -std=c++20 -fdump-tree-optimized="$NEW_NATIVE_WORK/gcc.opt"   gcc_unquoted.cc -o "$NEW_NATIVE_WORK/gcc-control"
python3 -B verify_gcc.py "$NEW_NATIVE_WORK/gcc-control"
~~~

The generator verifies exact content of the CSV provider, list and runtime,
and manifest; it replaces only the table/field representations at known
bounded parser anchors. The isolated build reads those retained bytes, not
arbitrary resolved imports. No full self-build or timing is needed.
