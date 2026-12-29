#!/usr/bin/env bash
set -euo pipefail
pinned=$(realpath "$1")
out=$(realpath -m "$2")
here=$(cd -- "$(dirname -- "$0")" && pwd)
seed="$pinned/znc"
pin=b287e04fe118595f577f877fae29f70bb87a8133
test "$(git -C "$pinned" rev-parse HEAD)" = "$pin"
git -C "$pinned" diff --quiet HEAD --
test "$(sha256sum "$seed" | cut -d ' ' -f1)" = 498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef
root=$(git -C "$pinned" rev-parse --show-toplevel)
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
git -C "$root" archive "$pin" zag-poc/{std,selfhost} |tar -x -C "$w"
cp "$here/gate.syl" "$w/zag-poc/selfhost/range_gate.syl"
(cd "$w/zag-poc"; timeout -k 5s 120s "$seed" build selfhost/range_gate.syl --no-analyze --no-zagd --no-foreground-cache -o "$w/gate") >&2
python3 -B "$here/verify.py" "$w/gate" "$pinned" "$w/run" > "$out"
