#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 4 ]]; then
  echo "Usage: $0 HISTORICAL_GIT_REPOSITORY EXTERNAL_EMPTY_DIR BASELINE_DRIVER CPU" >&2
  exit 2
fi
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(git -C "$1" rev-parse --show-toplevel)"
out="$(realpath -m -- "$2")"
base="$(realpath -- "$3")"
cpu="$4"
python3 - "$out" "$repo" "$base" <<'PY'
from hashlib import sha256
from pathlib import Path
import sys
out,repo,base=map(Path,sys.argv[1:])
assert not out.is_relative_to(repo) and not repo.is_relative_to(out), "output must be outside repository"
assert not out.exists() or (out.is_dir() and not any(out.iterdir())), "require empty output directory"
assert sha256(base.read_bytes()).hexdigest()=='15a828bac7290c9a628c7549be2d7d78d37a3e2c7c5c04803ee4ac450dc01508', "baseline mismatch"
PY
mkdir -p "$out"
git -C "$repo" archive ea97dbe2ab4582625db872f1dddd4dad60ef5bed zag-poc | tar -x -C "$out"
cd "$out/zag-poc"
python3 "$here/instrument.py"
sha256sum znc "$base" > "$out/provenance.txt"
{ time taskset -c "$cpu" timeout 540 ./znc --no-analyze --no-foreground-cache --no-zagd selfhost/native/peephole_source_probe.zag -o "$out/shadow-driver"; } > "$out/build.log" 2>&1
sha256sum "$out/shadow-driver" >> "$out/provenance.txt"
taskset -c "$cpu" python3 "$here/measure.py" "$out" "$base" | tee "$out/measurement.log"
