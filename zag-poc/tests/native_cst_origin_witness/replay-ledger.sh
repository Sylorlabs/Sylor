#!/usr/bin/env bash
set -euo pipefail
pin=$(realpath "$1")
out=$(realpath -m "$2")
here=$(cd -- "$(dirname -- "$0")" && pwd)
head=b287e04fe118595f577f877fae29f70bb87a8133
seed=$pin/znc
test "$(git -C "$pin" rev-parse HEAD)" = "$head"
git -C "$pin" diff --quiet HEAD --
test "$(sha256sum "$seed" | cut -d ' ' -f1)" = 498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
cp "$here/alias.syl" "$w/"
for m in base reuse; do
    mkdir "$w/$m"
    git -C "$(git -C "$pin" rev-parse --show-toplevel)" archive "$head" zag-poc/{std,selfhost} | tar -x -C "$w/$m"
    dst="$w/$m/zag-poc"
    cp "$here/observe.syl" "$dst/selfhost/"
    python3 -B - "$here" "$dst/selfhost/parse.syl" "$m" <<'PY'
import sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from parser_seam import instrumentation
p=Path(sys.argv[2])
p.write_bytes(instrumentation(p.read_bytes(),sys.argv[3]))
PY
    (cd "$dst"; timeout -k 5s 150s "$seed" build selfhost/observe.syl --no-analyze --no-zagd --no-foreground-cache -o observer)
done
python3 -B "$here/verify.py" "$w" "$pin" > "$out"
