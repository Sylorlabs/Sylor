# Independent scalar f64 residency holdout

The transposed direct-form-II biquad is not a stencil: two f64 delay
states cross each iteration, no memory is read twice or borrowed across
rows, and every multiplication, add and subtract keeps its source
ordering and rounds separately. Both standalone programs accept
`COUNT SEED`, generate the same runtime-dependent input, and emit all
f64 output samples then the two terminal states as little-endian
binary64 bytes. They have separate input/output allocations and neither
touches a host API in the hot kernel.

From the research checkout's `zag-poc/`, build the independent native
reference as follows. Set `SOURCE_DRIVER` to the absolute path to the
source-built focused driver and `SYLOR_CHECKOUT` to the pinned
current-source `zag-poc/` directory used to build it.

```sh
set -e
T="$PWD/tests/compiler_workload_probe"
D=$(mktemp -d)
g++ -std=c++20 -O3 -march=native -ffp-contract=off -fno-fast-math \
  -fno-tree-loop-vectorize -fno-tree-slp-vectorize \
  "$T/sylor_fp_biquad.cpp" -o "$D/biquad-cpp"
(cd "$SYLOR_CHECKOUT" && "$SOURCE_DRIVER" "$T/sylor_fp_biquad.syl" "$D/biquad-sylor")
python3 "$T/sylor_fp_biquad_oracle.py" "$D/biquad-sylor" "$D/biquad-cpp"
```

The verifier compares raw bits for each output sample and both final
states over 25 fixed and seeded cases, including an empty input, and
requires six invalid commands to fail closed without output. More
binaries may be passed for same-source A/B qualification. It uses
separate CPython binary64 arithmetic and little-endian double packing
rather than trusting either compiled program or a quantized checksum.
Run with a normal round-to-nearest-even FP environment; the fixture
uses bounded finite dyadic inputs, not a portable oracle for NaN
payloads, alternate rounding modes, or FTZ/DAZ behavior. These checks
measure correctness only, not a speedup. Timing the CLI also includes
setup and writing the raw bytes; don't label that kernel-only time.
