# Owned occupancy summary for the bounded in-memory KV provider

The pinned Sylor provider linearly probes every physical slot on a miss
and scans again for the first free slot on an absent insertion. This
private experiment keeps a bit per used slot while preserving the original
24-byte slots and standard provider layout. It walks only set bits in
ascending physical order and allocates the first clear bit within the
capacity domain. Lookup still reads real keys and compares in the same
physical order. An update to an existing key still succeeds at capacity.
Delete still zeros all three physical fields. Close resets the exact
standard fields and the private mask.

For capacity 64 and occupied indices 0, 17, 34, 63, an absent key requires
64 occupancy-slot inspections and 4 key comparisons in stock; the
candidate performs no occupancy-slot loads and still compares those four
keys. The mask operations and branches are not free. This is exact
logical work counted from the loops, not a measured speedup.

The induction invariant is that bit i is set iff live slot i is used,
with no outside-domain bits, and count agrees with occupancy. Open and
close establish the empty mask, only successful inserts/deletes change
it, and every output pointer is private and disjoint from the owner.
Admission requires exclusive state ownership from open to close, not
just a matching function name or layout. Exclude external writes,
shallow copies, escaping slot pointers, concurrent observers, and out
pointers aliasing slots or metadata. The witness demonstrates a raw write
for which stock sees a key but stale occupancy misses it. The prototype
is not an automatic admission check or a public safe wrapper; passing
raw pointers remains a test-only seam. No provider or compiler defaults
are modified.

Run `bash replay.sh /path/to/pinned/zag-poc` on Linux x86-64. It uses
the exact pinned provider bytes and tested compiler seed, checking over
10,000 operation pairs per target including physical slot contents,
returned index, count/status, cleared output, reuse, full and closed
operations, bit 63 and signed extrema. Stock conformance retains all
original test logic but replaces two import paths for compatibility with
the checked-in seed. The selected native TZCNT count is host-dependent;
generic must select none. No timing, matched C/C++ experiment, or
whole-program performance claim is made yet.
