#!/usr/bin/env bash
# DO NOT run until CPU/build approval; generation and compile only, no timing.
set -euo pipefail
compiler=$(realpath "$1")
root=$(realpath "$2") # isolated variant's zag-poc directory containing std/
here=$(cd "$(dirname "$0")" && pwd)
w=$(mktemp -d "$root/xrl-bench.XXXXXX")
printf 'receipts: %s\n' "$w"
python3 "$here/generate.py" "$w" "${3:-262144}"
modes=(exact f32 f64 numerator observer load)
cd "$w"
for i in "${!modes[@]}"; do
  m=${modes[$i]}
  "$compiler" "$m.syl" --target linux-x86_64 --image-layout=fixed --no-zagd --no-foreground-cache -o "syl-$m" > "$m.build.log" 2>&1
  gcc -std=c17 -O3 -march=native -ffp-contract=off -fexcess-precision=standard -DMODE="$i" "$here/control.c" -o "c-$m"
  g++ -x c++ -std=c++20 -O3 -march=native -ffp-contract=off -DMODE="$i" "$here/control.c" -o "cpp-$m"
done
python3 "$here/validate.py" "$w"
printf 'Row oracle verified; no benchmark timing yet.\n'
