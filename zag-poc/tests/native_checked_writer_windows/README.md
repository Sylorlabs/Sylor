# One checked output-window rule in two ordinary providers

Pin b287e04 and the checked-in ordinary x86-64 Linux seed. Baseline
imports the exact unchanged `std/http1.syl` and `std/zlib_store.syl`.
A separate replay overlay changes only a bounded HTTP response
serialization append and the stored-zlib **encode** payload loop to
try a shared checked window. No network is accessed and no decoder is
rewritten. The complete original per-byte route stays available.

In these exact closed callers, source and destination owners remain live,
the output is private until success, and no caller observes any intermediate
append. The rule checks the real source extent, both half-open byte windows,
no overlap, signed-address bounds, and spare destination capacity before
the copy. It writes through the existing compiler-owned copy helper
and commits length once, without growing or moving the owner. The HTTP
logical size/error checks still happen first; the stored zlib block length,
order and separate Adler pass are unchanged. Empty and out-of-range
requests, overlap, and exact touching windows have independent native
controls. Callers requiring growth take their old path. Exact SHA-pinned
provider source and explicit replay overlays are part of the local claim,
not an inference based on function names or mutable ownership annotations.

On 26 native conditions each, baseline and candidate matched **every**
wire byte or absence of output, public status and capacity, logical
allocation count, and allocator live bytes both while the output was
owned and after release. Stored
zlib has independent DEFLATE stored-block bytes, checksum and decode for
zero, small, 65,535/65,536, 131,071 and 524,288-byte inputs. HTTP covers
real status and cap outcomes (message/body/header boundaries,
invalid-argument priority and no-body status), with an actual
allocation-growth response at 524,288 bytes plus twelve headers.
The six selector controls check write sentinels and exact unchanged length
on refusal. No small case claims to hit the 256 MiB input-limit branch.
This is not a dynamic proof about arbitrary caller memory; alias/address
validity and initialized ranges come from the closed contexts plus
runtime guards. No relaxed limits, growth or allocation
observation are traded for speed in this experiment.

No timings, optimized C/C++ comparison, compiler inference or production
module/default change. An eventual compiler authority should carry
existing owner/capability/validated extent and explicit no-intermediate-
observation facts. Do not generalize to overlapping DEFLATE recurrences
or checksum/prefix reordering without separate semantics and controls.

```sh
bash replay.sh /path/to/pinned/Sylor/zag-poc /new/work
```
