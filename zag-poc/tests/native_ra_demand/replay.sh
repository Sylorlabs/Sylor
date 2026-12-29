#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
pin=$(realpath "$1")
work=$(realpath -m "$2")
test ! -e "$work"
test "$(git -C "$pin" rev-parse HEAD)" = b287e04fe118595f577f877fae29f70bb87a8133
test "$(sha256sum "$pin/znc" | cut -d ' ' -f1)" = 498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef
root=$(git -C "$pin" rev-parse --show-toplevel)
mkdir -p "$work/stock"
cp "$here"/{driver.syl,capture_driver.syl,recapture.sh,inject.py,audit.py,bench.py,stock_check.py} "$work"
git -C "$root" archive HEAD zag-poc/{std,selfhost} | tar -x -C "$work"
git -C "$root" archive HEAD zag-poc/{std,selfhost} | tar -x -C "$work/stock"
cd "$work/zag-poc"
cp "$work/driver.syl" selfhost/native/ra_demand_driver.syl
python3 -B "$work/inject.py" selfhost/native/regalloc.syl
timeout -k 5 180 "$pin/znc" build selfhost/native/ra_demand_driver.syl --strict --no-analyze --no-zagd --no-foreground-cache -o "$work/driver-final"
cd "$work/stock/zag-poc"
sed 's/regalloc_demand(source,mode)/regalloc(source)/' "$work/driver.syl" > selfhost/native/ra_demand_driver.syl
timeout -k 5 180 "$pin/znc" build selfhost/native/ra_demand_driver.syl --strict --no-analyze --no-zagd --no-foreground-cache -o "$work/driver-stock"
bash "$work/recapture.sh" "$pin" "$work" "$here/../native_frame_destination"
mv "$work/recaptured" "$work/captures"
python3 -B "$work/audit.py" > "$work/work-evidence.json"
python3 -B "$work/bench.py" > "$work/timing-evidence.json"
python3 -B "$work/stock_check.py" > "$work/stock-evidence.json"
