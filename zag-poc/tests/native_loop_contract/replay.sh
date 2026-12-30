#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
pin=$(realpath "$1")
w=$(realpath -m "$2")
prior="$here/../native_frame_contract"
bash "$prior/replay.sh" "$pin" "$w"
export PYTHONPATH="$here:$prior:$here/../native_frame_residency"
cp "$here/driver.syl" "$w/stock/zag-poc/selfhost/native/loop_driver.syl"
(cd "$w/stock/zag-poc"; timeout -k 5 420 "$pin/znc" build selfhost/native/loop_driver.syl --strict --no-analyze --no-zagd --no-foreground-cache -o "$w/loop-driver")
python3 -B "$here/model.py" > "$w/model.json"
python3 -B "$here/transform_test.py" "$w/captures"
python3 -B "$here/corpus.py" "$pin" "$w/loop"
cp "$w/loop/"{old,bounded}_{clock,verify}.syl "$w/zag-poc/"
(cd "$w/zag-poc"
for nm in old_clock old_verify bounded_clock bounded_verify; do
 "$w/driver" "$nm.syl" "$w/loop/$nm.raw" > "$w/loop/$nm.log"
 "$w/stock-driver" "$nm.syl" "$w/loop/$nm-stock.raw"
 cmp "$w/loop/$nm.raw" "$w/loop/$nm-stock.raw"
done
for kind in old_clock old_verify; do
 for mode in loop extent; do python3 -B "$here/transform.py" "$w/loop/$kind.raw" "$w/loop/$kind.log" "$w/loop/$kind-$mode.raw" "$mode" > "$w/loop/$kind-$mode.json"; done
done
for kind in clock verify; do
 for mode in off loop extent bounded; do
  nm=old_$kind; raw="$w/loop/$nm.raw"; changed="$raw"
  if [ "$mode" = bounded ]; then nm=bounded_$kind; raw="$w/loop/$nm.raw"; changed="$raw"; fi
  if [ "$mode" = loop ] || [ "$mode" = extent ]; then changed="$w/loop/$nm-$mode.raw"; fi
  "$w/loop-driver" "$nm.syl" "$raw" "$changed" "$w/loop/$kind-$mode.selected" "$w/loop/$kind-$mode"
 done
done
)
python3 -B "$here/selected_audit.py" "$w/loop" > "$w/loop/selected-evidence.json"
python3 -B "$here/verify.py" "$w/loop" > "$w/loop/verify-evidence.json"
gcc -O3 -march=native -std=c17 "$here/reference.c" -o "$w/loop/c-old"
gcc -O3 -march=native -std=c17 -DEXTENT "$here/reference.c" -o "$w/loop/c-extent"
g++ -O3 -march=native -std=c++20 -x c++ "$here/reference.c" -o "$w/loop/cpp-old"
g++ -O3 -march=native -std=c++20 -x c++ -DEXTENT "$here/reference.c" -o "$w/loop/cpp-extent"
g++ -O3 -march=native -std=c++20 -x c++ -DABI "$here/reference.c" -o "$w/loop/cpp-abi-old"
g++ -O3 -march=native -std=c++20 -x c++ -DABI -DEXTENT "$here/reference.c" -o "$w/loop/cpp-abi-extent"
for mode in off loop extent; do objdump -D -b binary -m i386:x86-64 -Mintel --start-address=232 "$w/loop/clock-$mode" > "$w/loop/$mode.dis"; done
for mode in cpp-old cpp-extent; do objdump -d -Mintel "$w/loop/$mode" > "$w/loop/$mode.dis"; done
python3 -B "$here/machine_audit.py" "$w/loop" > "$w/loop/machine-evidence.json"
python3 -B "$here/measure.py" "$w/loop" > "$w/loop/timing.json"
mkdir -p "$w/zag-poc/tests" "$w/loop/depth"
python3 -B "$here/depth_holdout.py" "$pin" "$w/zag-poc/tests/gfx_depth_holdout.syl"
(cd "$w/zag-poc"
 for kind in fill depth blend; do "$pin/znc" "$pin/tests/gfx1010_vm_$kind.syl" --target amdgpu-gfx1010 -o "$w/loop/depth/$kind.zgk"; done
 "$pin/znc" tests/gfx_depth_holdout.syl -o "$w/loop/depth/host"
 "$w/loop/depth/host" "$w/loop/depth/"{fill,depth,blend}.zgk > "$w/loop/depth/host.out"
 "$pin/znc" view tests/gfx_depth_holdout.syl --level native --symbol gfxvm_run_depth > "$w/loop/depth/view.txt" 2>&1
 cd tests
 "$w/driver" gfx_depth_holdout.syl "$w/loop/depth/host.raw" > "$w/loop/depth/host.log"
 "$w/stock-driver" gfx_depth_holdout.syl "$w/loop/depth/host-stock.raw"
)
python3 -B "$here/depth_audit.py" "$w/loop/depth" > "$w/loop/depth/evidence.json"
