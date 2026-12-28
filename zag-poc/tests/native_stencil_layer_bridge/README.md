# Stencil evidence → Performance then Efficiency

A **read-only policy bridge**, not a benchmark or a compiler feature. It
connects two real stencil candidates to the requested default ordering.
It reads pinned evidence from the existing native observation and source-plan
research probes, checks their digests and links, and independently checks 12
raw paired wall ratios for each of the two historically timed shapes against
the archived medians. No new measurement was made.

| Exact candidate | What the archived evidence supports | Default decision |
| --- | --- | --- |
| Hand-specialized clipped storage, cone vs base CLI modes, same ELF | Two large whole-process wall comparisons on CPU7, 12 pairs each, setup and observation charged. The archived 90% upper ratios are below 1 for these **two** shapes. | Stock: seven protected scenarios have no paired evidence. Some directly refuse in cone mode; that is not checked timing or a transparent fallback. |
| Source-generated cross-plan vs cross-stock, two different ELFs, full-size scratch allocations | Correctness and logical work counts only. The two geometrically matching large examples have different observed values from the hand-specialized fixtures; none of the hand timing receipts binds these generated builds/fixtures. | Stock: both historical receipts are non-comparable; no protected generated pair exists. |

The nine named scenarios are large center, large near edge, weak 9×9,
tiny 4×4, no-benefit 3×3, boundary point, zero steps, full grid, and multiple
points. Each is independent; none is replaced by an average, a work estimate,
a correctness check, or a C++ comparison. For full/multiple outputs the
generator's sample interface does not supply a matching emitted path. An
actual integration must protect original dispatch rather than count absent
work as a win. A full-schedule fallback alone doesn't prove identical timing.

## Policy shown

A receipt binds **both** artifacts (source, ELF, build evidence, role), exact
scenario and fixture, protocol/measurement scope/normalization, evidence
domain and output check. The protected key is **scenario × metric**; one
case name may have both wall and CPU requirements, and neither covers the
other. Duplicate compound keys are refused. Sample counts must be exact
integers (not booleans, floats or NaNs), and ratio bounds must be finite
Decimals. Missing, duplicate, mismatched, inconclusive or
output-different receipts cannot discharge a scenario. This conservative
demonstrator requires the upper bound strictly below 1; a bound touching 1
or a favorable point estimate alone does not establish non-regression.

* **Performance** selects only a candidate that clears every protected
  scenario against the incumbent, then retains its performance lock.
* **Efficiency** needs a comparable improvement in its named objective
  (peak scratch bytes over the protected set in the synthetic cases) and
  must pass every scenario directly against the incumbent and every retained
  Performance anchor. Original-stock comparison only, offsetting losses
  with wins, or chaining unrelated ratio medians is insufficient.
* **Rerun** gets a fresh attempt record. Failure cannot change the incumbent
  or erase old locks. Successful Performance reruns add anchors. This
  bridge does not schedule repeated measurements or correct repeated
  sampling. A real system must predeclare measurement methods and rerun
  budgets; it must not sample until a favorable result appears.

The prior native advisory benchmark selector uses a different sample rule
and does not provide layer locks; this bridge does not compile it or import
its noise allowance. Archived interval handling here is a research screen,
not a release-grade confidence procedure or proof of a performance floor.
Configurable layer order and custom layers are not implemented here.

**decisions.json** separates archive_only from synthetic_only. Synthetic
artifacts, measurements and costs show one-case regression, ceiling
uncertainty/equality, a rounded-away loss, wrong scope/normalization/domain,
wrong output, receipt duplicates, preserved anchors, and a permitted fully
covered replacement/rerun. They supply no missing real performance evidence.

## Reproduce from this probe directory

~~~sh
python3 -B verify.py ../native_observed_stencil_probe ../native_stencil_source_plan_probe > /tmp/stencil-layer-decisions.json
cmp decisions.json /tmp/stencil-layer-decisions.json
~~~

The inputs can be exact copies of those archives. No binaries or raw capture
are duplicated in this package.
