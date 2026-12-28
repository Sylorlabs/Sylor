#!/usr/bin/env bash
set -euo pipefail
src=$(realpath "$1")
seed=$(realpath "$2")
kit=$(cd -- "$(dirname -- "$0")" && pwd)
pin=b287e04fe118595f577f877fae29f70bb87a8133
test "$(git -C "$src" rev-parse HEAD)" = "$pin"
test "$(sha256sum "$seed" | cut -d ' ' -f 1)" = 498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
mkdir -p "$w/zag-poc/selfhost/native"
git -C "$src" archive "$pin" zag-poc/std | tar -x -C "$w"
git -C "$src" show "$pin:zag-poc/selfhost/native/ncodegen.syl" > "$w/zag-poc/selfhost/native/ncodegen.syl"
patch --batch -s -d "$w" -p1 < "$kit/route.patch"
cd "$w/zag-poc"
cat "$kit/route-harness.syl" > model.syl
sed -n '/^fn lower_zir_program_mode_cpu_impl(/,$p' selfhost/native/ncodegen.syl >> model.syl
timeout 15s "$seed" build model.syl --no-zagd --no-foreground-cache -o model
timeout 5s ./model >model.out 2>model.err
test ! -s model.out
test "$(grep -cFx 'native: verified Sylor IR authority is invalid; lowering refused' model.err)" -eq 256
test "$(grep -cFx 'native: checked Sylor IR transform cannot be consumed; lowering refused' model.err)" -eq 63
test "$(wc -l <model.err)" -eq 319
sed 's/object_mode,\&route,1);/object_mode,\&route,0);/' model.syl > mutant.syl
! cmp -s model.syl mutant.syl
timeout 15s "$seed" build mutant.syl --no-zagd --no-foreground-cache -o mutant
rc=0
timeout 5s ./mutant >mutant.out 2>mutant.err || rc=$?
test "$rc" -eq 1
echo '512 exact wrapper decisions checked; publication-fallback mutant rejected'
