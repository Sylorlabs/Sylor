#!/usr/bin/env bash
set -euo pipefail
pinned=$(realpath "$1")
out=$(realpath -m "$2")
here=$(cd -- "$(dirname -- "$0")" && pwd)
seed="$pinned/znc"
pin=b287e04fe118595f577f877fae29f70bb87a8133
test "$(git -C "$pinned" rev-parse HEAD)" = "$pin"
test "$(sha256sum "$seed" | cut -d ' ' -f1)" = 498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef
root=$(git -C "$pinned" rev-parse --show-toplevel)
mkdir "$out"
git -C "$root" archive "$pin" zag-poc/{std,selfhost} |tar -x -C "$out"
python3 -B "$here/make_gate.py" "$out/zag-poc/selfhost/span_gate.syl"
(cd "$out/zag-poc"; timeout -k 5s 120s "$seed" build selfhost/span_gate.syl --no-analyze --no-zagd --no-foreground-cache -o "$out/gate") >&2
python3 -B "$here/verify.py" "$out/gate" "$pinned" "$out/run" > "$out/evidence.json"
