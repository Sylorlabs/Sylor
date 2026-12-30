#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
w=$(realpath "$1");pin=$(realpath "$2");e=$(realpath -m "$3")
mkdir -p "$e/fixtures"
export PYTHONPATH="$here/../native_frame_contract:$here/../native_frame_residency"
cp "$here"/rect-*.syl "$w/zag-poc"
cp "$here/rect-clock.cpp" "$e/"
cp "$here/rect-perf.cpp" "$e/fixtures/replay-perf.cpp";cp "$here/rect-grid.cpp" "$e/fixtures/replay-grid.cpp"
(cd "$w/zag-poc"
 for n in rect-perf rect-grid rect-bits rect-variant rect-clock rect-alpha; do
  "$w/typed-ast-driver" "$n.syl" "$e/$n.json"
  "$w/driver" "$n.syl" "$e/$n.raw" > "$e/$n.log"
  "$w/stock-driver" "$n.syl" "$e/$n-stock.raw";cmp "$e/$n.raw" "$e/$n-stock.raw"
  "$w/loop-driver" "$n.syl" "$e/$n.raw" "$e/$n.raw" "$e/$n-off.selected" "$e/$n-off"
  # This is the host-qualified AVX2 research path, not portable dispatch.
  grep -q ' avx2 ' /proc/cpuinfo
  for lanes in 1 2 4; do
   python "$here/region.py" "$n.syl" "$e/$n.raw" "$e/$n.log" "$e/$n.json" "$e/$n-v$lanes.raw" "$lanes" > "$e/$n-v$lanes-proof.json"
   "$w/loop-driver" "$n.syl" "$e/$n.raw" "$e/$n-v$lanes.raw" "$e/$n-v$lanes.selected" "$e/$n-v$lanes"
  done
 done
 "$pin/znc" build rect-clock.syl --strict --cpu native --no-zagd --no-foreground-cache -o "$e/rect-clock-cli"
)
for kind in perf grid clock; do
 if [[ "$kind" == clock ]]; then source="$e/rect-clock.cpp";else source="$e/fixtures/replay-$kind.cpp";fi
 g++ -O3 -march=native -ffp-contract=off -fno-fast-math -std=c++20 "$source" -o "$e/rect-$kind-cpp"
 g++ -O3 -march=native -ffp-contract=off -fno-fast-math -fno-tree-loop-vectorize -fno-tree-slp-vectorize -std=c++20 "$source" -o "$e/rect-$kind-cppscalar"
done
taskset -c 0 python "$here/verify.py" "$e" > "$e/verification.json"
python "$here/machine_audit.py" "$e" > "$e/machine.json"
python "$here/geometry_model.py" > "$e/geometry-evidence.json"
python "$here/measure.py" "$e" > "$e/timing.json"
python "$here/clock_measure.py" "$e" > "$e/clock-timing.json"
python "$here/refusals.py" "$e" > "$e/refusal-evidence.json"
python "$here/alpha_verify.py" "$e" > "$e/alpha-evidence.json"
python "$here/fenv_guard.py" "$e" > "$e/fenv-evidence.json"
python "$here/other_phase.py" "$e" > "$e/other-phase.json"
