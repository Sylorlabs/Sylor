#!/usr/bin/env bash
set -euo pipefail
pinned=$(realpath "$1")
new=$(realpath -m "$2")
cpu="$3"
here=$(cd -- "$(dirname -- "$0")" && pwd)
mkdir "$new"
python3 -B "$here/build.py" "$pinned" "$new/sylor" --cpu "$cpu"
python3 -B "$here/build_gcc.py" "$here/csv_common.c" "$new/gcc" --cpu "$cpu"
python3 -B "$here/run.py" "$new/sylor/csv-span" "$new/gcc/csv-clock-c17" \
    "$new/gcc/csv-clock-cpp20" "$new/paired.csv" --verify --cpu "$cpu"
