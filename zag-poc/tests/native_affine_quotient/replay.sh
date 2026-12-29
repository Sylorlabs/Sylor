#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
pin=$(realpath "$1"); out=$(realpath -m "$2"); cpu=$3
prior="$here/../native_direct_range"
python3 -B "$here/prepare.py" "$pin" "$out"
cc -std=c17 -O3 -march=native -c "$prior/cmain.c" -o "$out/cmain.o"
cc -std=c17 -O3 -march=native "$prior/reference.c" "$out/cmain.o" -o "$out/c17"
c++ -std=c++20 -O3 -x c++ -march=native "$prior/reference.c" -x none "$out/cmain.o" -o "$out/cpp20"
python3 -B "$here/limits.py" "$out"
python3 -B "$here/test.py" "$out" "$cpu" "${@:4}"
python3 -B "$here/mutants.py" "$pin" "$out"
