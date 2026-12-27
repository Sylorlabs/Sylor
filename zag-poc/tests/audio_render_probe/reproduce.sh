#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
compiler="$(realpath "$1")"
work="$(mktemp -d)"
echo "evidence in $work"
python3 - "$here" "$work" <<'PY'
from pathlib import Path
import sys
here,work=map(Path,sys.argv[1:])
s=(here/'../../examples/audio_render.zag').read_bytes()
p,tail=s.split(b'fn main() i32 {',1)
assert b'print_f32(buf[1]);' in tail and p.count(b'fn renderBlock(')==1
(work/'driver.zag').write_bytes(p+(here/'harness.zag').read_bytes())
PY
cd "$work"
"$compiler" build driver.zag -o native --no-zagd --no-foreground-cache
g++ -O3 -march=native -fno-fast-math -ffp-contract=off -DMATCH_X87 "$here/reference.cpp" -o x87
g++ -O3 -march=native -fno-fast-math -ffp-contract=off "$here/reference.cpp" -o libm
g++ -O3 -march=native -fno-fast-math -ffp-contract=off -DMATCH_X87 -DKEEP_GAIN "$here/reference.cpp" -o x87_call
python3 -B "$here/run.py" "${2:-2}" "$work"
