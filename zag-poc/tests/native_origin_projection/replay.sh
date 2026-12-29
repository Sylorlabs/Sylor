#!/usr/bin/env bash
set -euo pipefail
root=$(realpath "$1")
seed=$(realpath "$2")
kit=$(cd -- "$(dirname -- "$0")" && pwd)
pin=b287e04fe118595f577f877fae29f70bb87a8133
test "$(sha256sum "$seed" | cut -d ' ' -f1)" = 498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
git -C "$root" archive "$pin" zag-poc/std zag-poc/selfhost | tar -x -C "$w"
cd "$w/zag-poc"
cp "$kit"/{origin_projection,origin_probe}.syl selfhost/
python3 -B "$kit/patch_zir.py" selfhost/zir.syl
timeout -k 5s 125s "$seed" build selfhost/origin_probe.syl --no-analyze --no-zagd --no-foreground-cache -o probe
for p in selfhost/native/{optimize,isa,elf}.syl; do
    echo "$p"
    timeout 30s ./probe "$PWD/$p" "$PWD/${p%/*}"
done | tee output.txt
python3 -B - <<'PY'
from pathlib import Path
for line in Path("output.txt").read_text().splitlines():
    if line.startswith("origins"):
        origins, funcs, uses, scan, search, setup, writes = map(int,line.split()[-7:])
        assert origins>0 and funcs>0 and uses>0 and setup>0 and writes>0
        assert search+setup <= scan//40
PY
