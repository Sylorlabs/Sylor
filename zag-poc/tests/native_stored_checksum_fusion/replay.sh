#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
pin=$(realpath "$1")
out=$(realpath -m "$2")
cpu=$3
python3 -B "$here/prepare.py" "$pin" "$out"
cp "$here/guards.syl" "$out"
(cd "$out"
 "$pin/znc" build guards.syl --strict --no-cache --no-analyze --no-zagd -o guards
 test "$(./guards)" = stored-window-tests-pass)
cc -std=c17 -O3 -march=native -c "$here/observe.c" -o "$out/observe.o"
cc -std=c17 -O3 -march=native -flto "$here/reference.c" "$out/observe.o" -o "$out/c17"
c++ -x c++ -std=c++20 -O3 -march=native -flto "$here/reference.c" -x none "$out/observe.o" -o "$out/cpp20"
python3 -B "$here/verify.py" "$out" "$cpu" "${@:4}"
