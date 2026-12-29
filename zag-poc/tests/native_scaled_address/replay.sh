#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
pin=$(realpath "$1")
work=$(realpath -m "$2")
test ! -e "$work"
test "$(git -C "$pin" rev-parse HEAD)" = b287e04fe118595f577f877fae29f70bb87a8133
test "$(sha256sum "$pin/znc" | cut -d ' ' -f1)" = 498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef
root=$(git -C "$pin" rev-parse --show-toplevel)
mkdir -p "$work"
git -C "$root" archive HEAD zag-poc/{std,selfhost} | tar -x -C "$work"
cd "$work/zag-poc"
cp "$here/driver.syl" selfhost/native/scale_driver.syl
cp "$here/encode_probe.syl" selfhost/native/
python3 -B "$here/inject.py" selfhost/native
for pair in 'scale_driver driver' 'encode_probe encode_probe'; do
    read -r src dst <<< "$pair"
    timeout -k 5 420 "$pin/znc" build "selfhost/native/$src.syl" --strict --no-analyze --no-zagd --no-foreground-cache -o "$work/$dst"
done
python3 -B "$here/verify.py" "$pin" "$work"
