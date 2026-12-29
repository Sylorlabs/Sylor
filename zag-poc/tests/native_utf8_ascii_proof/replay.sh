#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
pin=$(realpath "$1"); out=$(realpath -m "$2")
python3 -B "$here/prepare.py" "$pin" "$out"
test "$("$out/pages")" = utf8-pages-pass
cc -O3 -std=c17 -march=native -c "$here/harness.c" -o "$out/harness.o"
cc -O3 -std=c17 -march=native "$here/validator.c" "$out/harness.o" -o "$out/c17"
c++ -O3 -x c++ -std=c++20 -march=native "$here/validator.c" -x none "$out/harness.o" -o "$out/cpp20"
python3 -B "$here/test.py" "$out" "$3" "${@:4}"
