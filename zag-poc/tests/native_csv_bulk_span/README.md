# Guarded one-copy append for the private CSV span fixture

Research only. From the exact previously verified Sylor CSV fixture and
its pinned, unchanged std/csv, std/list, std/rt and manifest, the scratch
generator adds one arm. All three arms are in one ordinary strict Linux
x86-64 seed-emitted executable: unchanged stock table, unchanged original
per-byte span append, and guarded bulk span append. The original q_piece
body is retained. This does not change stock/compiler/default behavior.

## Exact cone

The only admitted call is the closed fixture's already validated span:
unchanged, live input obtained by the private read-file caller, a separate
private result array, no callbacks/storage aliases, no intermediate writes
observed, and length/extent metadata supplied by the validated parser.
The test mode with synthetic guards has separate proof obligations.

* Validate 0 <= a <= b <= input.len and 0 <= used <= storage, positive
  storage, nonnegative arithmetic, and half-open numerical disjointness
  between the complete input extent and destination allocation. A
  conservative positive address envelope below 2^62 keeps extent math
  representable on this x86-64 build. Touching half-open endpoints admit;
  true overlap/invalid metadata refuse without a copy. Empty spans never
  dereference an address.
* Check the unchanged logical output limit using n <= output_cap - used
  after admitting signed ranges. If it is exceeded, latch the same output
  failure; the parser still validates remaining input and publishes no
  partially written bytes. Allocation failure and differing allocator
  effects are not assumed to be equivalent.
* In bulk scope (need and current backing at most 1,048,576 bytes), compute
  the same final geometric capacity as repeated push would reach, then
  make at most one growth call for the entire span. On successful realloc
  the still-live independent input cannot alias the new allocation; use
  the now-current destination base. U8 addresses are byte-stride. One
  existing runtime _zag_memcpy writes exactly n bytes, then commit len.
* The representable region above the bulk scope retains the existing
  per-byte append. Need above 2^30 refuses rather than overflowing stock
  signed doubling. This fallback proof uses the closed ordinary list's
  initial capacity 64 and its geometric growth; the arithmetic interval
  check is not ownership/extent proof for arbitrary forged arrays.
  Allocation release and subsequent reads cannot observe capacities or
  how many historical intermediate growth operations were avoided.
* Separators use untouched scalar q_byte. Copy/growth counters, when
  enabled, refer only to the bulk span helper, not total native runtime
  allocations/copies (e.g. a comma can grow independently).

## Captured native evidence, no timing

* 2,484 exact executions: all 828 previous corpus/limit/format tuples,
  the unchanged stock and scalar arms and the guarded bulk arm, with an
  independent decoded-byte table oracle. Exact corpus plus expected wire
  digest is `7652d95a7b55afb7a7ae1f4a0d1f2eba2594a151d3760e589a1d1415d7237bdb`,
  the same cohort as the same-plan GCC verification.
* 136 more executions over 34 focused cases compare both old paths and
  bulk output with optional bulk counters. For one 65-byte span growth
  is one call to cap 128; one 257-byte span also makes one growth to 512
  (rather than separately calling growth at 128, 256, 512).
  At 1 MiB the bulk path copies once and grows once; 1 MiB+1 uses the
  exact old per-byte helper. Exact/one-over append or buffer limits,
  earlier bytes plus later growth, and a scalar separator that grows at
  the boundary are independently verified.
* Late malformed input after the private output cap fails parse where
  the valid near-twin still succeeds parsing and fails only encoding;
  neither publishes bytes. Both preserve the same three private bytes
  before the limit in these diagnostic fixtures.
* 13 pure numerical geometry controls (adjacency, overlap, identity,
  bounds, overflow envelope, empty/no deref) plus 15 actual copies with
  source and destination ending directly before separate PROT_NONE pages.
  Protected spans are 1/7/8/9/15/16/17/31/32/33/63/64/65/127/4095 bytes;
  destination data, source nonmutation and before-start sentinels match.
  The protected-page tests use valid disjoint ranges and no growth.
* The exact experimental ELF's runtime body at 0x40e280 has MOVDQU load
  0x40e2a3 and store 0x40e2b1, with explicit <=n checks before its 16-byte,
  8-byte, and byte work. This reuses the pinned compiler's existing SSE2
  copy primitive; it is not a new SIMD implementation. The tests contain
  no benchmark timing, aggregate allocator counts, or GCC speed claim.

## Replay without timing

```sh
python3 -B prepare.py "$PINNED_ZAG_POC" "$VERIFIED_SPAN_PROBE" "$NEW_EXTERNAL_WORK" --cpu 8
python3 -B verify.py "$VERIFIED_SPAN_PROBE" "$NEW_EXTERNAL_WORK" --cpu 8 > replay.json
cmp evidence.json replay.json
```

Use an allowed CPU and a new external work directory. PINNED_ZAG_POC is
Sylor b287e04fe118595f577f877fae29f70bb87a8133 with its pinned Linux x86-64
checked-in seed and 4096-byte pages. VERIFIED_SPAN_PROBE is the exact
previous CSV fusion experiment's probe.syl (pre-instrumentation); its
source SHA and all resolved module bytes are checked. The package includes
no executable, raw private records, or scratch path. No full compiler
bootstrap or public library behavior was tested.
