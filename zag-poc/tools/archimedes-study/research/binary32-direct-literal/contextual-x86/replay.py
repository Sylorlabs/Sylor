"""Reproduce 101 recorded native stage1 cases in disposable directories."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def run(argv, cwd, limit):
    return subprocess.run(argv, cwd=cwd, capture_output=True, timeout=limit)

if len(sys.argv) != 4:
    raise SystemExit("Usage: replay.py BASE DIRECT CONTEXT")
root = Path(__file__).resolve().parent
compilers = dict(zip(("base", "direct", "context"), [str(Path(a).resolve(strict=True)) for a in sys.argv[1:]]))
expected = json.loads((root / "receipts/results.json").read_text())
for index, item in enumerate(expected):
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        case = root / "fixtures" / item["case"]
        for path in case.iterdir():
            if path.suffix in (".syl", ".mod"):
                shutil.copyfile(path, tmp / path.name)
        artifact = tmp / "test.elf"
        result = run([compilers[item["role"]], item["source"], "-o", str(artifact), "--no-foreground-cache", "--no-zagd", "--archimedes-math=" + item["mode"]], tmp, 20)
        assert result.returncode == item["compile"], (index,item,result.stderr.decode(errors="replace"))
        if result.returncode != 0:
            assert not artifact.exists() and item["run"] is None, (index,item)
            continue
        assert sha(artifact) == item["artifact_sha"], (index,"artifact SHA",item)
        if item["run"] is not None:
            result = run([str(artifact)], tmp, 8)
            assert result.returncode == item["run"], (index,item)
            assert hashlib.sha256(result.stdout).hexdigest() == item["stdout_sha"], (index,"stdout SHA",item)
print(f"Verified {len(expected)} recorded results.")
