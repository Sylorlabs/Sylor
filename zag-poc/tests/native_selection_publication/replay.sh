#!/usr/bin/env bash
set -euo pipefail
src=$(realpath "$1")
seed=$(realpath "$2")
kit=$(cd -- "$(dirname -- "$0")" && pwd)
pin=b287e04fe118595f577f877fae29f70bb87a8133
test "$(sha256sum "$seed" | cut -d ' ' -f1)" = 498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
git -C "$src" archive "$pin" zag-poc/std zag-poc/selfhost/native/{znc,ncodegen,foreground_cache}.syl | tar -x -C "$w"
cd "$w/zag-poc"
python3 -B "$kit/../native_required_selection/patch_integration.py" selfhost/native
python3 -B "$kit/extract_publish.py" selfhost/native before.syl
cp before.syl after.syl
python3 -B "$kit/patch_mode.py" after.syl
for f in before after; do
  cat "$kit/driver.syl" >> "$f.syl"
  "$seed" build "$f.syl" --no-zagd --no-analyze --no-foreground-cache -o "$f"
done
printf 'fn main() i32 {return 42;}\n' > tiny.syl
"$seed" build tiny.syl --no-zagd --no-analyze --no-foreground-cache -o tiny
umask 077
python3 -B "$kit/verify.py" after tiny | cmp "$kit/observed.json" -
python3 -B "$kit/verify_mode.py" before after tiny
