#!/usr/bin/env python3
"""Falsify raw-IR field type authority under source lexical shadowing."""
import argparse
import re
import subprocess
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("source_root", type=Path)
p.add_argument("out", type=Path)
a = p.parse_args()
root, out = a.source_root.resolve(), a.out.resolve()
assert subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip() == (
    "b287e04fe118595f577f877fae29f70bb87a8133")
out.mkdir(parents=True, exist_ok=False)
znc = root / "znc"
for stem, raw_type in (("scope-restore", "i64"), ("scope-narrow", "i32"), ("capture", "i64")):
    src = Path(__file__).parent.resolve() / "fixtures" / f"{stem}.syl"
    # Display lowering only. Standard compilation below leaves analysis enabled.
    trace = subprocess.check_output([znc, "view", src, "--level", "native",
        "--no-zagd", "--no-analyze", "--vectorize=off"], cwd=root, text=True)
    queries = re.findall(r"(?m)^\s*%\w+ = zag\.field (%\w+) : (i\d+)$", trace)
    assert len(queries) == 2 and queries[0] == queries[1] and queries[0][1] == raw_type
    assert "lowering=verified-ast-bridge" in trace
    if stem == "scope-restore":
        assert "coverage_complete=1 coverage_errors=0 origin_complete=1 origin_exact=1" in trace
    executable = out / f"{stem}.elf"
    subprocess.run([znc, src, "-o", executable, "--no-zagd", "--no-foreground-cache"],
                   cwd=root, check=True, stdout=subprocess.DEVNULL)
    check = subprocess.run([executable], capture_output=True, timeout=10)
    assert (check.returncode, check.stdout, check.stderr) == (42, b"", b"")
    summary = [line for line in trace.splitlines()
               if "schema=" in line or "zag.field" in line or "lowering=" in line]
    print(stem, *summary, "stock ELF exit=42", sep="\n")
