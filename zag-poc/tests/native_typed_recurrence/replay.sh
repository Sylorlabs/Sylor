#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
pin=$(realpath "$1")
w=$(realpath -m "$2")
bash "$here/../native_loop_contract/replay.sh" "$pin" "$w"
export PYTHONPATH="$here:$here/../native_frame_contract:$here/../native_frame_residency"
cp "$here/ast_driver.syl" "$w/stock/zag-poc/selfhost/typed_ast_driver.syl"
(cd "$w/stock/zag-poc"; timeout -k 5 300 "$pin/znc" build selfhost/typed_ast_driver.syl --strict --no-analyze --no-zagd --no-foreground-cache -o "$w/typed-ast-driver")
python3 -B "$here/corpus.py" "$pin" "$w/typed" "$w/loop"
python3 -B "$here/prepare.py" "$pin" "$w" "$here"
t="$w/typed"
(cd "$w/zag-poc"
 for name in providers hash_capture checker_capture checker_capture_alpha hash_capture_alpha checker_clock checker_verify checker_qr_clock checker_qr_verify hash_clock hash_verify; do
  "$w/typed-ast-driver" "$name.syl" "$t/$name.json"
  if [ "$name" = providers ]; then continue; fi
  "$w/driver" "$name.syl" "$t/$name.raw" > "$t/$name.log"
  "$w/stock-driver" "$name.syl" "$t/$name-stock.raw";cmp "$t/$name.raw" "$t/$name-stock.raw"
 done
 for name in map_workload map_verify; do
  "$w/driver" "$name.syl" "$t/$name.raw" > "$t/$name.log"
  "$w/stock-driver" "$name.syl" "$t/$name-stock.raw";cmp "$t/$name.raw" "$t/$name-stock.raw"
 done
 cd tests/stdlib
 "$w/driver" map.syl "$t/map_upstream.raw" > "$t/map_upstream.log"
 "$w/stock-driver" map.syl "$t/map_upstream-stock.raw";cmp "$t/map_upstream.raw" "$t/map_upstream-stock.raw"
)
python3 -B "$here/model.py" > "$t/model-evidence.json"
python3 -B "$here/refusal.py" "$t"
python3 -B "$here/lower.py" "$w/captures/providers.raw" "$w/captures/providers.log" "$t/providers.json" ztp_parse_i32 "$t/providers-new.raw" > "$t/providers-proof.json"
(cd "$w/zag-poc"
 "$w/loop-driver" providers.syl "$w/captures/providers.raw" "$t/providers-new.raw" "$t/providers-post.selected" "$t/providers-post"
 "$t/providers-post" > "$t/providers-post.out"; cmp "$t/providers-post.out" providers.expected
 for pair in 'checker_capture ztc_parse_i32' 'hash_capture hash_key' 'checker_capture_alpha scan_checked' 'hash_capture_alpha modular_scan' 'checker_clock ztc_parse_i32' 'checker_verify ztc_parse_i32' 'hash_clock hash_key' 'hash_verify hash_key' 'map_workload hash_key' 'map_verify hash_key'; do
  set -- $pair; name=$1; func=$2; ast="$t/$name.json"
  if [[ "$name" == map_* ]]; then ast="$t/hash_capture.json"; fi
  python3 -B "$here/lower.py" "$t/$name.raw" "$t/$name.log" "$ast" "$func" "$t/$name-new.raw" > "$t/$name-proof.json"
  "$w/loop-driver" "$name.syl" "$t/$name.raw" "$t/$name.raw" "$t/$name-off.selected" "$t/$name-off"
  "$w/loop-driver" "$name.syl" "$t/$name.raw" "$t/$name-new.raw" "$t/$name-on.selected" "$t/$name-on"
  if [[ "$name" == *capture* ]]; then "$t/$name-off" > "$t/$name-off.out";"$t/$name-on" > "$t/$name-on.out";cmp "$t/$name-off.out" "$t/$name-on.out"; fi
 done
 for name in checker_qr_clock checker_qr_verify; do
  "$w/loop-driver" "$name.syl" "$t/$name.raw" "$t/$name.raw" "$t/$name.selected" "$t/$name"
 done
 cd tests/stdlib
 python3 -B "$here/lower.py" "$t/map_upstream.raw" "$t/map_upstream.log" "$t/hash_capture.json" hash_key "$t/map_upstream-new.raw" > "$t/map_upstream-proof.json"
 "$w/loop-driver" map.syl "$t/map_upstream.raw" "$t/map_upstream.raw" "$t/map_upstream-off.selected" "$t/map_upstream-off"
 "$w/loop-driver" map.syl "$t/map_upstream.raw" "$t/map_upstream-new.raw" "$t/map_upstream-on.selected" "$t/map_upstream-on"
 "$t/map_upstream-off" > "$t/map_upstream-off.out";"$t/map_upstream-on" > "$t/map_upstream-on.out"
 cmp "$t/map_upstream-off.out" "$t/map_upstream-on.out"
 printf '6\n1\n22\n6\n0\n100\n0\n' | cmp - "$t/map_upstream-on.out"
)
python3 -B "$here/selected_audit.py" "$t" > "$t/selected-evidence.json"
python3 -B "$here/verify.py" "$t" "$w/loop" > "$t/verify-evidence.json"
python3 -B "$here/map_verify.py" "$t" > "$t/map-verify-evidence.json"
for mode in old qr; do
 flags=""; if [ "$mode" = qr ]; then flags=-DQR; fi
 gcc -O3 -march=native -std=c17 $flags "$here/checker_ref.c" -o "$t/checker-c-$mode"
 g++ -O3 -march=native -std=c++20 -x c++ $flags "$here/checker_ref.c" -o "$t/checker-cpp-$mode"
 g++ -O3 -march=native -std=c++20 -x c++ -DABI $flags "$here/checker_ref.c" -o "$t/checker-cpp-abi-$mode"
done
gcc -O3 -march=native -std=c17 "$here/hash_ref.c" -o "$t/hash-c"
g++ -O3 -march=native -std=c++20 -x c++ "$here/hash_ref.c" -o "$t/hash-cpp"
g++ -O3 -march=native -std=c++20 -x c++ -DABI "$here/hash_ref.c" -o "$t/hash-cpp-abi"
gcc -O3 -march=native -std=c17 "$here/map_ref.c" -o "$t/map-c"
g++ -O3 -march=native -std=c++20 -x c++ "$here/map_ref.c" -o "$t/map-cpp"
for role in checker_clock-off checker_clock-on hash_clock-off hash_clock-on; do objdump -D -b binary -m i386:x86-64 -Mintel --start-address=232 "$t/$role" > "$t/$role.dis"; done
python3 -B "$here/machine_audit.py" "$t" > "$t/machine-evidence.json"
python3 -B "$here/measure.py" "$t" "$w/loop" > "$t/timing.json"
python3 -B "$here/map_measure.py" "$t" > "$t/map-timing.json"
