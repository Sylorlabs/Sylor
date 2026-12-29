#!/usr/bin/env bash
set -euo pipefail
pin=$(realpath "$1")
new=$(realpath -m "$2")
cpu="$3"
here=$(cd -- "$(dirname -- "$0")" && pwd)
old=$(cd "$here/../native_csv_warm_comparison" && pwd)
mkdir "$new"; mkdir "$new/recipe"
cp "$old/build.py" "$new/recipe/"
python3 -B "$here/prepare_clock.py" "$old/probe.syl" "$here/bulk.syl" "$new/recipe/probe.syl"
python3 -B "$new/recipe/build.py" "$pin" "$new/sylor" --cpu "$cpu"
python3 -B "$old/build_gcc.py" "$old/csv_common.c" "$new/gcc" --cpu "$cpu"
PYTHONPATH="$old" python3 -B "$here/run.py" "$new/sylor/csv-span" "$new/gcc/csv-clock-c17" \
    "$new/gcc/csv-clock-cpp20" "$new/paired.csv" --verify --cpu "$cpu"
