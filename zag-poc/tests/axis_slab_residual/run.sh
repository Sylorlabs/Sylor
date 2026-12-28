#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -lt 4 ] || [ "$#" -gt 5 ] || { [ "$#" -eq 5 ] && [ "$5" != "--verify-only" ]; }; then
  echo "Usage: $0 WORK_DIR /path/to/zag-poc /path/to/focused-driver CPU [--verify-only]" >&2
  exit 2
fi
here="$(cd "$(dirname "$0")" && pwd)"
out="$(realpath -m -- "$1")"
src="$(realpath -- "$2")"
driver="$(realpath -- "$3")"
cpu="$4"
python3 - "$out" "$src" "$here" <<'PYGUARD'
from pathlib import Path
import sys
out, src, here = map(Path, sys.argv[1:])
roots = [src]
if here.parent.name == "tests":
    roots.append(here.parent.parent)
if any(out.is_relative_to(root) or root.is_relative_to(out) for root in roots):
    raise SystemExit("WORK_DIR must be outside the compiler source tree")
PYGUARD
bash "$src/tests/axis_slab_probe/build.sh" "$out/control-build" "$driver" "$src"
python "$here/inline.py" "$out/control-build" --out "$out/inline-build"
for f in inline inline-trace; do
  "$driver" "$out/inline-build/$f.syl" "$out/inline-build/$f-sylor"
done
sha256sum "$out/inline-build/"*-sylor
args=()
if [ "$#" -eq 4 ]; then args+=(--csv "$out/paired.csv"); fi
python "$here/trial.py" --controls "$out/control-build" --inline "$out/inline-build" --cpu "$cpu" "${args[@]}"
