# Kintsura flow: held-out ordinary-source probe (blocked native)

One test harness for actual pinned Kintsura, not a Kintsura change or a new
schedule. Each of seven trials allocates one owned `flow.Field`, initializes
it (plus actual `flow.add` when needed), calls the unchanged public
`flow.step`, observes one actual `flow.sample`, then destroys the field.
Words are printed without floating-point-to-integer numeric conversion, using
the upstream `tests/flow_web.syl` binary64 bit-extraction idiom.

**Status:** the one checked-in Linux seed invocation exited 1 before emitting
an ELF. It resolves `std:rt` to `std/rt.zag`, which is absent in the pinned
tree; `std/rt.syl` exists. The compiler source at the same commit explicitly
appends `.syl` in `selfhost/parse.syl` (`std_import_name`), so the failure is
a concrete seed/source resolver mismatch, not proof that the current
compiler source or Kintsura flow is wrong. Whether a compatible native
compiler accepts and emits this exact edition-2027 fixture is unverified.
No extension shim, modified tool source, dialect downgrade, substitute
stencil, retry, output crop, C++ comparison or timing was used.

## Exact model evidence

`oracle.py` is a full-grid independent binary64 model using two coordinate
maps and ordinary ordered CPython arithmetic. `model.json` is **model
only**, including expected future native words, not observed native output.

* A two-cells-away bump changes the center result from
  `3ff0000000000000` to `3fefda30d640973d`; tension zero keeps the center
  unchanged. Fractional and clamped-corner samples also have exact witnesses.
* Reversing face application changes the selected 4×4 case by one ULP:
  `3ff896047ad32aed` ordered vs `3ff896047ad32aec` reversed. A tolerance
  check could incorrectly admit this transformation.
* A single public `step(.025)` includes **two** internal substeps. The
  (8,4) bump gives center `3ff0000000000000` after the first and
  `3ff00022e69cb0af` after the second. A future one-substep plan must use
  the original output here, not admit based only on public call count.

## Reproduce without changing the providers

Use an external scratch tree with clean public Kintsura
`82c548e3c433f53bc1cd372cdec4654faa1dd41c` checked out as `kintsura` and
Sylor `b287e04fe118595f577f877fae29f70bb87a8133` as `Sylor` or a directory
symlink with the same name. Keep the upstream Kintsura edition-2027 manifest
and `std -> ../Sylor/zag-poc/std` unchanged. Exact blob and compiler pins
are in `build-evidence.json`. Copy the test as an untracked path; tracked
files should remain clean.

```sh
python3 -B oracle.py
cp flow_observe.syl "$SCRATCH/kintsura/tests/sylor_flow_observe_native.syl"
cd "$SCRATCH/kintsura"
taskset -c 2 timeout 60 "$SCRATCH/Sylor/zag-poc/znc" \
  tests/sylor_flow_observe_native.syl --no-zagd --analyze-strict --no-cache \
  -o "$SCRATCH/flow-observe"
```

That command reproduces the seed failure, not a timing or a successful native
test. Before attempting schedule transfer, first obtain a compatible ordinary
Linux CLI with verified provenance and confirm that untouched runtime/math/flow
plus this fixture emit the seven independent expected words.
