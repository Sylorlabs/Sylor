#!/usr/bin/env bash
set -euo pipefail
if (( $# < 3 || $# > 4 )); then
    echo "usage: $0 /path/to/clean-b287e04/zag-poc /path/to/source-driver /path/to/new-scratch [--verify-only]" >&2
    exit 2
fi
root=$(realpath "$1")
driver=$(realpath "$2")
out=$(realpath -m "$3")
mode=${4:-}
if [[ -n "$mode" && "$mode" != '--verify-only' ]]; then echo "unknown mode: $mode" >&2; exit 2; fi
here=$(cd "$(dirname "$0")"; pwd)
cpu=${CPU:-1}
ref=ce7fe6f1d1097fb9a0763c5cad91db2460dae6e7b528b1a92ab396375e7c17ca
test "$(sha256sum "$driver" | cut -d' ' -f1)" = "$ref"
gitroot=$(git -C "$root" rev-parse --show-toplevel)
case "$out/" in "$gitroot/"*|"$here/"*) echo 'output inside sources' >&2; exit 2;; esac
mkdir "$out"
python3 -B "$here/prepare.py" "$root" "$out/snapshot" >"$out/source-sha256.txt"
for variant in base window; do (
    cd "$out/snapshot/$variant"
    for entry in codec.syl boundary.syl tests/original.syl; do
        name=$(basename "$entry" .syl)
        timeout 60 taskset -c "$cpu" "$driver" "$entry" "./$name.elf" >"$name.build.log" 2>"$name.stderr"
        test ! -s "$name.stderr"
        cmp "$name.build.log" <(printf 'verified-ast-bridge\nast-subset\n')
    done
    timeout 60 taskset -c "$cpu" ./boundary.elf >boundary.result
    grep -qx 537240 boundary.result
    timeout 60 taskset -c "$cpu" ./original.elf >original.result
    grep -qx 'General zlib inflate: pass=14 fail=0' original.result
); done
cmp "$out/snapshot/base/boundary.result" "$out/snapshot/window/boundary.result"
cmp "$out/snapshot/base/original.result" "$out/snapshot/window/original.result"
g++ -O3 -march=native -std=c++20 "$here/libz.cpp" -lz -o "$out/snapshot/libz.elf"
args=()
if [[ -n "$mode" ]]; then args+=("$mode"); fi
python3 -B "$here/evaluate.py" "$out/snapshot" "$out/run" --cpu "$cpu" "${args[@]}" | tee "$out/results.txt"
