#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
pinned=$(realpath "$1"); out=$(realpath -m "$2"); cpu="$3"
pin=b287e04fe118595f577f877fae29f70bb87a8133
test "$(git -C "$pinned" rev-parse HEAD)" = "$pin"
test "$(sha256sum "$pinned/znc" | cut -d ' ' -f1)" = 498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef
root=$(git -C "$pinned" rev-parse --show-toplevel)
w=$(mktemp -d); trap 'rm -rf "$w"' EXIT
git -C "$root" archive "$pin" zag-poc/{std,selfhost} | tar -x -C "$w"
cd "$w/zag-poc"
cp "$here/capture.syl" selfhost/native/forward_capture.syl
timeout -k 5 480 "$pinned/znc" build selfhost/native/forward_capture.syl --strict --no-analyze --no-zagd --no-foreground-cache -o "$w/capture"
cp "$here/../native_forwarding_codegen/driver.syl" selfhost/native/forward_probe.syl
python3 -B "$here/../native_forwarding_shape/inject.py" selfhost/native/ncodegen.syl
timeout -k 5 480 "$pinned/znc" build selfhost/native/forward_probe.syl --strict --no-analyze --no-zagd --no-foreground-cache -o "$w/driver"
mkdir "$w/stage"; cp "$here/encoder.syl" .
for mode in off on; do "$w/driver" encoder.syl . "$w/stage/$mode" "$mode" fixture > "$w/stage/$mode.log"; done
cp "$w/stage/off" "$w/stage/copy"
python3 -B "$here/verify.py" "$w/capture" "$w/stage" "$pinned" "$out" "$cpu"
