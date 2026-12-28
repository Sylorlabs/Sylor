#!/bin/bash
set -euo pipefail
p=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
r=$(realpath "$1"); e=$(realpath "$2"); out=$(realpath -m "$3")
test ! -e "$out"
mkdir -p "$out"
for f in "$p"/fixtures/*.syl; do
 n=$(basename "$f" .syl)
 (cd "$r"; timeout 25 ./znc "$f" --strict --no-zagd --no-foreground-cache -o "$out/$n.native") >"$out/$n.native.log" 2>&1
 rc=0; "$out/$n.native" || rc=$?
 test "$rc" = 42
 (cd "$r"; timeout 25 ./znc "$f" --strict --target wasm --no-zagd --no-foreground-cache -o "$out/$n.stock.wasm") >"$out/$n.stock.log" 2>&1
 for m in base fix; do "$e" "$f" "$out/$n.$m.wasm" "$m"; done
done
node "$p/verify.mjs" "$out"
