#!/usr/bin/env bash
set -euo pipefail
pin=$(realpath "$1")
work=$(realpath -m "$2")
here=$(cd -- "$(dirname -- "$0")" && pwd)
mkdir "$work"
python3 -B "$here/build.py" "$pin" "$work/base"
python3 -B "$here/verify.py" "$work/base/probe" > "$work/base.json"
cp -a "$work/base" "$work/checked"
python3 -B "$here/apply_window.py" "$work/checked"
sed -i '1a @import("std/writer_window.syl")' "$work/checked/probe.syl"
cp "$here/guards.syl" "$work/checked/"
(cd "$work/checked"
 "$pin/znc" build probe.syl --strict --no-cache --no-analyze --no-zagd -o candidate
 "$pin/znc" build guards.syl --strict --no-cache --no-analyze --no-zagd -o guards
 test "$(./guards)" = six-window-tests-pass)
python3 -B "$here/verify.py" "$work/checked/candidate" > "$work/checked.json"
python3 - "$work" "$here" <<'PY'
from pathlib import Path
import json,sys
work,here=map(Path,sys.argv[1:])
a,b=(json.loads((work/x).read_text()) for x in ('base.json','checked.json'))
assert a['results']==b['results']
for role,z in [('base',a),('checked',b)]:
    p=here/(role+'.json')
    if p.exists():assert json.loads(p.read_text())==z
print('same exact wire and public allocator/cleanup receipts',a['conditions'])
PY
