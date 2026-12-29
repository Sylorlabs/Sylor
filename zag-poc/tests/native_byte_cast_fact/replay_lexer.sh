#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "$0")" && pwd)
pin=$(realpath "$1")
lower=$(realpath "$2")
finish=$(realpath "$3")
out=$(realpath -m "$4")
cpu=$5
root=$(git -C "$pin" rev-parse --show-toplevel)
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
git -C "$root" archive b287e04fe118595f577f877fae29f70bb87a8133 zag-poc/{std,selfhost} | tar -x -C "$w"
python3 -B "$d/verify_lexer.py" "$pin" "$lower" "$finish" "$w/zag-poc" "$cpu" > "$out"
cp "$w/zag-poc/lex-pairs.csv" "$out.csv"
