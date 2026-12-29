#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
pinned=$(realpath "$1"); out=$(realpath -m "$2")
pin=b287e04fe118595f577f877fae29f70bb87a8133
test "$(git -C "$pinned" rev-parse HEAD)" = "$pin"
test "$(sha256sum "$pinned/znc" | cut -d ' ' -f1)" = 498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef
root=$(git -C "$pinned" rev-parse --show-toplevel)
w=$(mktemp -d); trap 'rm -rf "$w"' EXIT
git -C "$root" archive "$pin" zag-poc/{std,selfhost} | tar -x -C "$w"
cd "$w/zag-poc"
python3 -B "$here/prepare.py" selfhost/native
if [ "${3:-}" = "--view" ]; then
    cp "$here/view_driver.syl" selfhost/native/view_driver.syl
    timeout -k 5 150 "$pinned/znc" build selfhost/native/view_driver.syl --strict --no-analyze --no-zagd --no-foreground-cache -o "$w/view-driver"
    python3 -B "$here/verify_view.py" "$pinned" "$w/view-driver" "$w/run" > "$out"
    exit
fi
if [ "${3:-}" != "--authority" ]; then
    cp "$here/../native_forwarding_selfuse/capture.syl" selfhost/native/forward_capture.syl
    timeout -k 5 500 "$pinned/znc" build selfhost/native/forward_capture.syl --strict --no-analyze --no-zagd --no-foreground-cache -o "$w/capture"
    timeout -k 5 180 "$pinned/znc" build selfhost/native/encode_captured_probe.syl --strict --no-analyze --no-zagd --no-foreground-cache -o "$w/captured-driver"
    python3 -B "$here/verify.py" "$w/captured-driver" "$pinned" "$w/zag-poc/selfhost/native" "$w/run" "$w/capture" > "$out"
    exit
fi
timeout -k 5 500 "$pinned/znc" build selfhost/native/encode_publication_probe.syl     --strict --no-analyze --no-zagd --no-foreground-cache -o "$w/driver"
python3 -B "$here/verify.py" "$w/driver" "$pinned" "$w/zag-poc/selfhost/native" "$w/run" > "$out"
