#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
pin=$(realpath "$1")
w=$(realpath -m "$2")
test ! -e "$w"
test "$(git -C "$pin" rev-parse HEAD)" = b287e04fe118595f577f877fae29f70bb87a8133
test "$(sha256sum "$pin/znc" | cut -d ' ' -f1)" = 498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef
root=$(git -C "$pin" rev-parse --show-toplevel)
mkdir -p "$w/stock"
git -C "$root" archive HEAD zag-poc/{std,selfhost} | tar -x -C "$w"
git -C "$root" archive HEAD zag-poc/{std,selfhost} | tar -x -C "$w/stock"
cp "$here/driver.syl" "$w/zag-poc/selfhost/native/fc_driver.syl"
cp "$here/driver.syl" "$w/stock/zag-poc/selfhost/native/fc_driver.syl"
python3 -B "$here/inject.py" "$w/zag-poc/selfhost/native"
(cd "$w/zag-poc"; timeout -k 5 420 "$pin/znc" build selfhost/native/fc_driver.syl --strict --no-analyze --no-zagd --no-foreground-cache -o "$w/driver")
(cd "$w/stock/zag-poc"; timeout -k 5 420 "$pin/znc" build selfhost/native/fc_driver.syl --strict --no-analyze --no-zagd --no-foreground-cache -o "$w/stock-driver")
bash "$here/capture.sh" "$pin" "$w" "$here/../native_frame_destination"
python3 -B "$here/providers.py" "$pin" "$w/zag-poc/providers.syl"
(cd "$w/zag-poc"; "$w/driver" providers.syl "$w/captures/providers.raw" > "$w/captures/providers.log"; "$w/stock-driver" providers.syl "$w/providers-stock.raw")
cmp "$w/captures/providers.raw" "$w/providers-stock.raw"
(cd "$w/zag-poc"
cp "$pin/tests/semantic/"{defer_basic,scoping_block_shadow}.syl .
cp "$pin/tests/differential/t50_catch_reuse.syl" .
cp "$here/defer_region.syl" .
for name in defer_basic scoping_block_shadow t50_catch_reuse defer_region; do
 "$w/driver" "$name.syl" "$w/captures/$name.raw" > "$w/captures/$name.log"
 "$w/stock-driver" "$name.syl" "$w/$name-stock.raw"
 cmp "$w/captures/$name.raw" "$w/$name-stock.raw"
done
"$pin/znc" build providers.syl --strict --no-analyze --no-zagd --no-foreground-cache -o "$w/providers-seed"
"$w/providers-seed" > "$w/providers-seed.out"
cmp "$w/providers-seed.out" providers.expected
"$pin/znc" build defer_region.syl --strict --no-analyze --no-zagd --no-foreground-cache -o "$w/defer-seed"
"$w/defer-seed" > "$w/defer-seed.out"
printf '40\n41\n' | cmp - "$w/defer-seed.out"
)
python3 -B "$here/audit_test.py"
python3 -B "$here/audit.py" "$w" "$here/../native_ra_demand/recapture-evidence.json" > "$w/evidence.json"
