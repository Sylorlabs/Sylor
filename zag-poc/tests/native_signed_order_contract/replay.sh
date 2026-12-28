#!/usr/bin/env bash
set -euo pipefail
seed=$(realpath "$1")
here=$(cd -- "$(dirname -- "$0")" && pwd)
cd "$here"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 -B synthesize.py contract.json --seed "$seed" --work "$work/valid" > "$work/replay.json"
cmp receipt.json "$work/replay.json"
python3 -B - "$seed" "$work" <<'PY'
import json
from pathlib import Path
import subprocess
import sys

from synthesize import BAD, CONTRACT

seed, work = sys.argv[1], Path(sys.argv[2])
cases = {}
for name, tree in BAD.items():
    path = work / (name + ".json")
    path.write_text(json.dumps(tree))
    cases[name] = ("contract.json", "--candidate", str(path))
for name,obj in (
    ("wrong-width", {**CONTRACT,"result":"i64"}),
    ("not-blank", {**CONTRACT,"body":["ret","lo"]}),
):
    path = work / (name + ".json")
    path.write_text(json.dumps(obj))
    cases[name] = (str(path),)
duplicate = work / "duplicate-key.json"
duplicate.write_text('{"body":null,' + json.dumps(CONTRACT)[1:])
cases["duplicate-key"] = (str(duplicate),)
for name,args in cases.items():
    out = work / (name + "-out")
    run = subprocess.run([sys.executable,"-B","synthesize.py",*args,"--seed",seed,"--work",str(out)],
                         capture_output=True,text=True,timeout=5)
    assert run.returncode!=0 and run.stderr.startswith("refused: ") and not out.exists(), (name,run)
print(f"Verified native receipt and {len(cases)} refusals before filesystem output")
PY
