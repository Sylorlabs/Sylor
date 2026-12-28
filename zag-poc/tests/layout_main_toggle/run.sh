#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 5 ]]; then
    echo "Usage: $0 MAIN_GIT_REPO EXTERNAL_EMPTY_DIR STOCK_FOCUSED_DRIVER BUILD_CPU VERIFY_CPU" >&2
    exit 2
fi
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(git -C "$1" rev-parse --show-toplevel)"
out="$(realpath -m -- "$2")"
stock="$(realpath -- "$3")"
cpu="$4"; verify_cpu="$5"
python3 - "$out" "$repo" "$stock" <<'PY'
from pathlib import Path
from hashlib import sha256
import sys
o,r,b=map(Path,sys.argv[1:])
assert not (o.is_relative_to(r) or r.is_relative_to(o)), 'use external scratch'
assert not o.exists() or (o.is_dir() and not any(o.iterdir())), 'require empty output'
assert sha256(b.read_bytes()).hexdigest()=='ce7fe6f1d1097fb9a0763c5cad91db2460dae6e7b528b1a92ab396375e7c17ca', 'stock focused driver mismatch'
PY
mkdir -p "$out/controls"
git -C "$repo" archive b287e04fe118595f577f877fae29f70bb87a8133 zag-poc | tar -x -C "$out"
cp -R "$here/fixtures/." "$out/controls/"
cp "$here/verify-modes.sh" "$out/"
cd "$out/zag-poc"
python3 "$here/port.py" "$here"
{ time taskset -c "$cpu" timeout 600 ./znc --no-analyze --no-foreground-cache --no-zagd selfhost/native/layout_toggle_driver.syl -o "$out/layout-toggle-driver"; } > "$out/build.log" 2>&1
sha256sum znc "$out/layout-toggle-driver" > "$out/provenance.txt"
for f in nested aligned-child growing-prefix two-ordinals repeated-child alias-generic repr direct; do
  src="$out/controls/$f.syl"; if [[ "$f" == alias-generic ]]; then src="$out/zag-poc/tests/module_alias_generic/main.syl"; fi
  taskset -c "$verify_cpu" "$stock" "$src" "$out/controls/$f.prior"
done
taskset -c "$verify_cpu" bash "$out/verify-modes.sh"
