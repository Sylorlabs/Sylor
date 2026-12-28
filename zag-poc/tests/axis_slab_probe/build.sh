#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -lt 2 ] || [ "$#" -gt 3 ]; then
  printf 'Usage: %s OUT_DIR FOCUSED_DRIVER [PINNED_ZAG_POC_SOURCE]\n' "$0" >&2
  exit 2
fi
here="$(cd "$(dirname "$0")" && pwd)"
out="$(python3 -c 'from pathlib import Path; import sys; print(Path(sys.argv[1]).resolve())' "$1")"
driver="$(realpath -- "$2")"
[ -x "$driver" ]
args=()
if [ "$#" -eq 3 ]; then args+=(--source-root "$3"); fi
python3 "$here/generate.py" --out "$out" "${args[@]}"
cd "$out"
g++ --version | sed -n '1p'
sha256sum "$driver"
for filename in base stage base-trace stage-trace slab-controls; do
  "$driver" "$out/$filename.syl" "$out/$filename-sylor"
  if [ "$filename" != slab-controls ]; then
    g++ -O3 -march=native -ffp-contract=off -std=c++20 "$filename.cpp" -o "$filename-cpp"
  fi
done
sha256sum base-sylor stage-sylor base-cpp stage-cpp
