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
cp "$here/driver.syl" selfhost/native/induction_driver.syl
python3 -B "$here/inject.py" selfhost/native/ncodegen.syl
timeout -k 5 420 "$pin/znc" build selfhost/native/induction_driver.syl --strict --no-analyze --no-zagd --no-foreground-cache -o "$work/driver"
python3 -B "$here/verify.py" "$pin" "$work"
