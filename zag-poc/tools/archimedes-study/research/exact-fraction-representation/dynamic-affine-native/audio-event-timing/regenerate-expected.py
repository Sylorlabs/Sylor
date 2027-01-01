#!/usr/bin/env python3
"""Generate canonical expected output stream from the independent exact/IEEE oracle.
This is NOT a native run; compare its hash with the historical actual output hash.
"""
import argparse
import hashlib
import json
from pathlib import Path
from oracle import expected_rows
if not __debug__:
    raise SystemExit("assertions required")
p=Path(__file__).resolve().parent
a=argparse.ArgumentParser()
a.add_argument("--output",type=Path,help="optional new file, never overwrite existing")
args=a.parse_args()
h=hashlib.sha256()
rows=fields=0
out=args.output.open("xb") if args.output else None
try:
    for row,_ in expected_rows(0):
        b=("\n".join(map(str,row))+"\n").encode("ascii")
        h.update(b);rows+=1;fields+=len(row)
        if out: out.write(b)
finally:
    if out: out.close()
actual=json.loads((p/"receipts/actual-results.json").read_text())
assert rows==actual["events"] and fields==actual["actual_exact_output_checks"]+actual["actual_approx_control_checks"]
assert h.hexdigest()==actual["actual_output_sha256"]
print(json.dumps(dict(scope="regenerated expected model only, no native rerun",events=rows,scalar_fields=fields,sha256=h.hexdigest(),matches_historical_actual_hash=True),indent=2))
