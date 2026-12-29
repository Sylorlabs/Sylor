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
cp "$here/../native_forwarding_selfuse/capture.syl" selfhost/native/forward_capture.syl
cp "$here/../native_encode_once/encode_once.syl" selfhost/native/
cp "$here/../native_encode_linked/linked.syl" selfhost/native/
cp "$here/signed.syl" selfhost/native/
python3 -B "$here/extract.py" selfhost/native/x86.syl selfhost/native/rel.syl
python3 -B "$here/prepare.py" selfhost/native/signed_probe.syl
timeout -k 5 480 "$pinned/znc" build selfhost/native/forward_capture.syl --strict --no-analyze --no-zagd --no-foreground-cache -o "$w/capture"
timeout -k 5 240 "$pinned/znc" build selfhost/native/signed_probe.syl --strict --no-analyze --no-zagd --no-foreground-cache -o "$w/probe"
python3 -B "$here/verify.py" "$w/probe" "$w/capture" "$pinned" "$out" "$cpu"
