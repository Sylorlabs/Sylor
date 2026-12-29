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

## Same-plan timing pilot

Run `python3 -B timing.py /path/to/pinned/zag-poc "$(mktemp -d)" 2`.
The setup occupancy mask and every timed operation/key/value come from
a runtime file. Each role executes one pass over 16,384 operations;
mode selection is outside traversal. Separate case setup timers include
open/fill/delete and bitmap maintenance. Main timings include the common
write of every result/value to prefaulted memory, but not input, setup,
snapshot, output, or independent verification. Churn includes bitmap
maintenance. A Python oracle compares all observations and all final
physical slots plus count/open/status, not just a digest. Cache history
after role-specific setup need not be identical, and no timing implies
an OS- or bare-metal-level guarantee. C has one matched 24-byte AoS slot
and 40-byte metadata record, and uses guarded `__builtin_ctzll` on the
native CPU. An optimizer may fuse bit arithmetic or retain hot state.

AMD EPYC 9V74 CPU2, pinned seed `--cpu native`, GCC/G++ 14.2.0
`-O3 -march=native -flto`. Two warmups then 15 randomized blocks per case
and language, including a repeat of the stock route to show noise.
All 540 recorded results matched the independent oracle byte-for-byte.
Ratios are medians paired by block, with order stats 4 and 12 as an
exploratory sign interval (not corrected for multiple fixtures).

* Sparse cap64, slots 0/17/34/63: stock performs 766,088 logical
  occupancy-slot inspections over the stream and both plans compare
  53,244 keys. Sylor bitmap/stock = 0.1801 [0.0914, 0.2375], about
  5.55x faster on this sparse case. C++ also benefits, ratio 0.2626
  [0.1388, 0.4851]. Sylor is 2.25x slower than matched bitmap C++
  (paired ratio 2.2479 [1.5608, 5.0067]).
* Dense and tiny workloads did not clear the no-regression gate in Sylor.
  For churn, its ratio 0.8432 [0.5885, 1.0008] nearly but does not exclude
  parity. Do not apply the bitmap as an unconditional default or select
  a density threshold from this pilot.
