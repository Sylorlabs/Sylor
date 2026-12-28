#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 4 ]]; then
  echo "Usage: $0 HISTORICAL_GIT_REPO EXTERNAL_EMPTY_DIR BASELINE_DRIVER CPU" >&2
  exit 2
fi
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(git -C "$1" rev-parse --show-toplevel)"
out="$(realpath -m -- "$2")"
baseline="$(realpath -- "$3")"
cpu="$4"
python3 - "$out" "$repo" "$baseline" <<'PY'
from hashlib import sha256
from pathlib import Path
import sys
out,repo,base=map(Path,sys.argv[1:])
assert not out.is_relative_to(repo) and not repo.is_relative_to(out), "output must be outside source"
assert not out.exists() or (out.is_dir() and not any(out.iterdir())), "require empty output"
assert sha256(base.read_bytes()).hexdigest()=='15a828bac7290c9a628c7549be2d7d78d37a3e2c7c5c04803ee4ac450dc01508', "baseline mismatch"
PY
mkdir -p "$out/controls"
git -C "$repo" archive ea97dbe2ab4582625db872f1dddd4dad60ef5bed zag-poc | tar -x -C "$out"
cp "$here/check-native.sh" "$out/"
cp "$here/fixtures/"*.zag "$out/controls/"
cd "$out/zag-poc"
python3 "$here/repeat-driver.py"
python3 "$here/prefix.py"
{ time taskset -c "$cpu" timeout 540 ./znc --no-analyze --no-foreground-cache --no-zagd selfhost/native/peephole_source_probe.zag -o "$out/candidate-driver"; } > "$out/build.log" 2>&1
sha256sum znc "$baseline" "$out/candidate-driver" > "$out/provenance.txt"
for fixture in nested-layout aligned-nested same-a same-b; do
  "$baseline" "$out/controls/$fixture.zag" "$out/controls/$fixture.base" owned
done
rc=0
"$baseline" "$out/controls/missing.zag" "$out/controls/missing.base" owned 2>"$out/controls/missing.stderr" || rc=$?
test "$rc" = 2; test ! -e "$out/controls/missing.base"
BASELINE_DRIVER="$baseline" bash "$out/check-native.sh"
python3 -B "$here/measure.py" "$baseline" "$out/candidate-driver" --src-root "$out/zag-poc" --out "$out/timing" --cpu "$cpu"
