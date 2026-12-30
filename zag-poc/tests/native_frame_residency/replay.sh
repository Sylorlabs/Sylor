#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
pin=$(realpath "$1")
w=$(realpath -m "$2")
prior="$here/../native_frame_contract"
bash "$prior/replay.sh" "$pin" "$w"
export PYTHONPATH="$prior"
cp "$here/driver.syl" "$w/stock/zag-poc/selfhost/native/residency_driver.syl"
(cd "$w/stock/zag-poc"; timeout -k 5 420 "$pin/znc" build selfhost/native/residency_driver.syl --strict --no-analyze --no-zagd --no-foreground-cache -o "$w/residency-driver")
python3 -B "$here/proof_test.py" "$w/captures"
python3 -B "$here/proof.py" "$w/captures/providers.raw" "$w/captures/providers.log" "$w/providers-resident.raw" > "$w/provider-proof.json"
(cd "$w/zag-poc"
"$w/residency-driver" providers.syl "$w/captures/providers.raw" "$w/captures/providers.raw" "$w/providers-off.selected" "$w/providers-off"
"$w/residency-driver" providers.syl "$w/captures/providers.raw" "$w/providers-resident.raw" "$w/providers-on.selected" "$w/providers-on"
"$w/providers-off" > "$w/providers-off.out"
"$w/providers-on" > "$w/providers-on.out"
cmp "$w/providers-off.out" providers.expected
cmp "$w/providers-on.out" providers.expected
)
mkdir "$w/bench"
python3 -B "$here/benchmark.py" "$pin" "$w/bench"
python3 -B "$here/verify_corpus.py" "$w/bench" source
cp "$w/bench/"residency_{bench,verify}.syl "$w/zag-poc/"
(cd "$w/zag-poc"
for name in bench verify; do
 "$w/driver" "residency_$name.syl" "$w/bench/$name.raw" > "$w/bench/$name.log"
 "$w/stock-driver" "residency_$name.syl" "$w/bench/$name-stock.raw"
 cmp "$w/bench/$name.raw" "$w/bench/$name-stock.raw"
 python3 -B "$here/proof.py" "$w/bench/$name.raw" "$w/bench/$name.log" "$w/bench/$name-resident.raw" > "$w/bench/$name-proof.json"
 "$w/residency-driver" "residency_$name.syl" "$w/bench/$name.raw" "$w/bench/$name.raw" "$w/bench/$name-off.selected" "$w/bench/$name-off"
 "$w/residency-driver" "residency_$name.syl" "$w/bench/$name.raw" "$w/bench/$name-resident.raw" "$w/bench/$name-on.selected" "$w/bench/$name-on"
done
)
python3 -B "$here/selected_audit.py" "$w" > "$w/selected-evidence.json"
python3 -B "$here/verify_corpus.py" "$w/bench" check > "$w/bench/verify-evidence.json"
gcc -O3 -march=native -std=c17 "$here/reference.c" -o "$w/bench/ref-c"
g++ -O3 -march=native -std=c++20 -x c++ "$here/reference.c" -o "$w/bench/ref-cpp"
python3 -B "$here/measure.py" "$w/bench" > "$w/bench/timing.json"
