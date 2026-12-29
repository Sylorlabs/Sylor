# Independent ZIR select falsifiers, ordinary stock fixture

This package does not implement or exercise a new matcher. It imports the
**unchanged actual** examples/utils.syl at b287e04 via a relative qualified
import and compares its native clamp to independently specified total signed
behavior and an ordinary source representation of the ordered selects.

Pinned clamp's priority is: if v < lo, return lo; otherwise if v > hi,
return hi; otherwise return v. Both comparisons use the original v. Under
inverted endpoints it differs from the earlier max(lo,min(v,hi)) experiment
in two of thirteen weak order classes. For (v,lo,hi) = (7,7,2) and
(9,7,2), pinned returns 2 and nested min/max returns 7.

* 2,270 runtime signed-clamp records, 4,540 exact result words from actual
  imported and source-reexpressed routes. All 13 three-variable weak orders
  are independently checked and ABI inputs include signed boundary values.
* 25 guarded-effect records check return and pointed state; selected cases
  pass a null destination only when the write arm must not execute. Native
  view reveals **effect mask zero but incomplete ZIR coverage** for this
  function, with the actual pointer store absent from that IR. Do not use
  the zero mask as evidence of purity when coverage is incomplete.
* 15 guarded-division records protect earlier returns even with a zero
  divisor or the INT32_MIN/-1 boundary pair in the inactive arm. That pair is
  an edge case, not a claim that the stock native encoder would issue a
  hardware trap (it has a special -1 path). The completely covered ZIR
  has the guarded divsi and nonzero effect mask. No unsafe eager mutant
  is run.
* 150 rank/payload records span all 75 weak orders over four i32 ranks.
  Strict comparisons retain the first identity on ties, observable in
  separately supplied full-width i64 payloads. Numeric rank alone cannot
  verify returned identity; matching only conditions is not enough.
  Native 8-argument handling and 64-bit payload extremes are included.

All results are ordinary stock-seed results. The binary's mixed fixture
uses the verified AST bridge, not a candidate optimizer. The independent
native metadata is bound to the exact emitted ELF bytes. Use the same
caller/records to falsify a future selected route, but keep provenance
of that altered compiler/frontend separate. No timing or performance claim.

~~~sh
python3 -B probe.py "$PIN" "$NEW_EXTERNAL_WORK" --cpu 2 > replay.json
cmp evidence.json replay.json
(
  cd "$NEW_EXTERNAL_WORK"
  "$PIN/znc" view tests/probe.syl --level native --no-zagd --no-analyze     --no-foreground-cache > root-holdout.view
)
python3 -B view_audit.py "$NEW_EXTERNAL_WORK" | cmp zir-evidence.json -
~~~

PIN is the absolute path to the clean exact b287e04 zag-poc checkout.
The package contains no binary/provider copy, only pins and fixtures.
