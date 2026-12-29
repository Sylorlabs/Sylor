#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
pin=$(realpath "$1"); out=$(realpath -m "$2")
test "$(git -C "$pin" rev-parse HEAD)" = b287e04fe118595f577f877fae29f70bb87a8133
test "$(sha256sum "$pin/znc" | cut -d ' ' -f1)" = 498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef
test "$(sha256sum "$pin/std/range.syl" | cut -d ' ' -f1)" = 1a61f7146d7dfb00a8be13e9b305f44636dc55d55a356765b3c9188b1ca34434
mkdir -p "$out/std"
cat "$pin/std/range.syl" "$here/direct.syl" > "$out/std/range.syl"
cp "$here/probe.syl" "$out"
(cd "$out"; "$pin/znc" build probe.syl --strict --no-analyze --no-zagd --no-foreground-cache -o probe)
cc -std=c17 -O3 -march=native -c "$here/cmain.c" -o "$out/cmain.o"
cc -std=c17 -O3 -march=native "$here/reference.c" "$out/cmain.o" -o "$out/c17"
c++ -std=c++20 -O3 -x c++ -march=native "$here/reference.c" -x none "$out/cmain.o" -o "$out/cpp20"
python3 -B "$here/test.py" "$out" "$3" "${@:4}"
