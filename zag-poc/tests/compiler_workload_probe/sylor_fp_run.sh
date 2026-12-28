#!/usr/bin/env bash
# Usage: bash sylor_fp_run.sh OUT BASE_CHECKOUT EXP_CHECKOUT LEGACY_DRIVER REGION_DRIVER CPU
# The two checkouts are zag-poc directories on the pinned source. Drivers
# are already built separately; OUT will contain regenerated fixtures and results.
set -euo pipefail
if [[ "$#" != 6 ]]; then
    echo "usage: $0 OUT BASE_CHECKOUT EXP_CHECKOUT LEGACY_DRIVER REGION_DRIVER CPU" >&2
    exit 2
fi
T=$(cd "$(dirname "$0")" && pwd)
root=$(realpath "$T/../..")
mkdir -p "$1"
out=$(realpath "$1")
base=$(realpath "$2")
candidate=$(realpath "$3")
old_driver=$(realpath "$4")
new_driver=$(realpath "$5")
cpu="$6"
fixtures="$out/fixtures"
mkdir -p "$fixtures"
workloads="$root/benchmarks/rattle-head-to-head"
stencil_ref="$workloads/ref_cpp/stencil_2d_bench.cpp"
cp "$workloads/workloads/stencil_2d_bench.zag" "$fixtures/stencil.syl"
cp "$workloads/equivalent_workloads/ray_tracer/ray_tracer.zag" "$fixtures/ray.syl"
printf '%s\n' 'fn add(x:i32,y:i32)i32{return x+y;} fn main()i32{return add(17,25);}' > "$fixtures/direct.syl"
python3 "$T/sylor_row_cursor.py" "$fixtures/stencil.syl" "$stencil_ref" "$fixtures"
compile_syl() {
    local name=$1 src=$2
    (cd "$base"; "$old_driver" "$src" "$out/$name-legacy")
    (cd "$candidate"; "$new_driver" "$src" "$out/$name-region")
}
for name in bits refusals effects; do compile_syl "$name" "$T/sylor_fp_$name.syl"; done
cmp "$out/refusals-legacy" "$out/refusals-region"
"$out/effects-legacy"
"$out/effects-region"
if cmp -s "$out/effects-legacy" "$out/effects-region"; then
    echo 'expected admitted child under legacy call parent' >&2
    exit 1
fi
compile_syl loop "$base/benchmarks/cases/loop_chain.syl"
compile_syl ray "$fixtures/ray.syl"
compile_syl direct "$fixtures/direct.syl"
for name in loop ray direct; do cmp "$out/$name-legacy" "$out/$name-region"; done
compile_syl stencil "$fixtures/stencil.syl"
for name in indexed-grid cursor-grid cursor-perf; do compile_syl "$name" "$fixtures/$name.syl"; done
compile_syl biquad "$T/sylor_fp_biquad.syl"
for name in stencil indexed-grid cursor-grid cursor-perf biquad; do
    case "$name" in
      stencil) src="$stencil_ref";;
      biquad) src="$T/sylor_fp_biquad.cpp";;
      *) src="$fixtures/$name.cpp";;
    esac
    common=(-std=c++20 -O3 -march=native -ffp-contract=off -fno-fast-math)
    g++ "${common[@]}" -fno-tree-loop-vectorize -fno-tree-slp-vectorize "$src" -o "$out/$name-scalar-cpp"
    if [[ "$name" != biquad ]]; then
        g++ "${common[@]}" "$src" -o "$out/$name-fast-cpp"
    fi
done
python3 "$T/sylor_fp_bits.py" "$out"/bits-{legacy,region}
python3 "$T/sylor_fp_biquad_oracle.py" "$out"/biquad-{legacy,region,scalar-cpp}
python3 "$T/sylor_hot_slot_disasm.py" "$out"/stencil-{legacy,region} "$out"/cursor-perf-{legacy,region}
python3 "$T/sylor_hot_slot_abi.py" "$out"/stencil-{legacy,region} "$out"/cursor-perf-{legacy,region}
python3 "$T/sylor_fp_trial.py" "$out" --cpu "$cpu" --csv "$out/paired.csv"
