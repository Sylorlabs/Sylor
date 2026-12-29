#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
pin=$(realpath "$1"); out=$(realpath -m "$2")
python3 -B "$here/../native_affine_quotient/prepare.py" "$pin" "$out" --sources-only
python3 -B "$here/../native_range_cost/reuse.py" "$out"
git -C "$pin" diff --quiet HEAD -- std/utf8.syl
cp "$pin/std/utf8.syl" "$out/std/"
cp "$here/utf.syl" "$out/"
for x in probe utf;do
    (cd "$out"; timeout -k 5 120 "$pin/znc" build "$x.syl" --strict --no-analyze --no-zagd --no-foreground-cache -o "$x")
    python3 -B "$here/patch.py" "$out/$x"
done
cp "$out/probe" "$out/probe-copy"
cc -std=c17 -O3 "$here/alias.c" -o "$out/alias"
"$out/alias"
python3 -B "$here/verify.py" "$out" "$3"
