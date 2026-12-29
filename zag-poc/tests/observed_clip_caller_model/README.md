# Source-bound clip/hit/scroll state falsification fixture

**A checked behavioral model, not a Kintsura execution, not a rendered
toolkit demo, and not a native/compiler or timing result.** The fixture pins
the actual Kintsura 82c548e3 source paths and bytes for kit/kit.syl,
kit/scroll.syl, kit/tokens.syl and gfx/raster.syl and checks relevant ordered
clauses. It deliberately avoids the incompatible historical seed build.
There is no Kintsura edit or automatic pass.

The modeled observer includes logical and surface clip state, transformed
clip-apply inputs, active/saved origin, viewport registration order, virtual
visibility counters and transitions, bounded diagnostic counters, ordered hit
geometry/state/label identity and exact label bytes, and exact opaque pixel
marker bytes. Label owner identifiers stand in for native pointer identity;
they are not native addresses. The synthetic opaque marker uses the raster
clipping clauses but is **not** actual shadow, theme, glyph, blending, or
scroll chrome output. Scroll modeling covers viewport/bleed and the prefix
of sv_end through state update, clip restoration and virtual state clearing;
offsets in the fixture are exact eighth points and do not claim arbitrary
float behavior. The marker is painted only after those modeled sv_end steps.
Range checks deliberately refuse states with any signed-i32 intermediate
outside its domain.

## One safe reuse candidate in this scope

Keep a two-entry store of immutable **pure projection results** keyed by
logical clip coordinates, applicable horizontal origin, positive device scale
and current surface width/height. The value includes both translated/scaled
coordinates and surface-clamped coordinates. Even when reusable, replay the
physical apply and all four stores to the **current** surface. Do not cache,
fuse or suppress registry/hit recording, label payload, capacity, diagnostic,
store or restore effects. A separate modeled caller may change the current
surface clip between equal apply requests, so “same projection” cannot mean
“no writes.” That fails the included negative test.

On the explicit repeated **32-frame fixture** the model executes 65 clip
applies, 260 surface-coordinate stores, 16 tight viewport registrations and
24 ordered hit records in each mode. Pure projection evaluations are
**65 → 2**, with 63 exact-key reuses. An additional 160 seeded bounded
state sequences preserve all modeled observers (800 projection evaluations
omitted across those generated cases). This is a count of operations in a
deliberate projection representation, not an instruction count, cache
profitability verdict, claim of how often Kintsura repeats those requests, or
measured speed. Key checks and retaining the projection may cost more than
the pure arithmetic for some workloads.

## Independent witnesses and counterfactuals

* A logical miss [120,120) under origin 7 and scale 2 passes [254,254) to
  the surface and writes an empty device state even beyond its width.
  No content pixel is written; substituting a scalar no-write-on-miss
  interval helper would leave stale drawable state.
* A 44-point visible span is recordable. A normally 100-point target
  narrowed to 43 is dropped; hdrop increments **even with a full hit
  table**. A nominally undersized 43-point target can record its full
  original bounds outside the current clip, so audit can flag it.
  Nonzero origin and disabled recording suppress hit-side effects.
  Audit overflow asserts the exact bounded tolerance behavior separately.
* Scroll bleed expands only the draw clip, not the registered viewport.
  Chrome sees the restored surface clip transformed with the **saved**
  origin, while the call returns the original active origin and clears
  virtualization before chrome; pixel witness and exact event order
  distinguish each. Pull state is captured before the pinned anchor changes
  the offset.

Five hand-tested scenarios, 12 deliberate wrong models rejected, and 160
bounded randomized state sequences are recorded in evidence.json. A future
native consumer must compare actual owned renderer pixels, hit entries and
restoration order with a compatible compiler before timing or changing
defaults. Do not transfer the previous standalone interval performance
numbers or claim this model represents the full toolkit.

~~~sh
python3 -B replay.py "$PINNED_KINTSURA" > replay.json
cmp evidence.json replay.json
~~~

PINNED_KINTSURA is the Kintsura checkout at the exact commit given above.
Dependency files are read only to bind the model to the audited snapshot.
