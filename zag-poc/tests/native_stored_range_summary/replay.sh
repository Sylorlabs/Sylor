#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
pin=$(realpath "$1")
out=$(realpath -m "$2")
python3 -B "$here/prepare.py" "$pin" "$out"
cp "$here/guards.syl" "$out"
(cd "$out"; "$pin/znc" build guards.syl --strict --no-cache --no-analyze --no-zagd -o guards; test "$(./guards)" = forty-guard-pages-pass)
python3 -B "$here/c_group.py" "$out/group.c"
cc -O3 -std=c17 -march=native -c "$here/../native_stored_checksum_fusion/observe.c" -o "$out/observe.o"
cc -O3 -std=c17 -march=native -flto "$out/group.c" "$out/observe.o" -o "$out/c17"
c++ -O3 -x c++ -std=c++20 -march=native -flto "$out/group.c" -x none "$out/observe.o" -o "$out/cpp20"
python3 -B "$here/test.py" "$out" "$3" "${@:4}"
