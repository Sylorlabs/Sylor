#!/usr/bin/env python3
"""Pin prepared, unqualified harness imports by absolute file path and SHA."""
import argparse, hashlib, json, re
from pathlib import Path

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("prepared",type=Path)
a=p.parse_args()
root=a.prepared.resolve()
results={}
for name in ("trace","timed"):
    snap=root/name
    entry=snap/"selfhost/research_parser_frontend.syl"
    files={};visiting=set()
    def walk(p):
        p=p.resolve()
        assert p.is_relative_to(snap),(name,p)
        if p in files: return
        assert p not in visiting,(name,p)
        visiting.add(p)
        b=p.read_bytes()
        for m in re.finditer(rb'^\s*@import\("([^"\n]+)"\)',b,re.M):
            walk(p.parent/m[1].decode())
        visiting.remove(p)
        files[p]=hashlib.sha256(b).hexdigest()
    walk(entry)
    assert len(files)==14
    results[name]={"entry":str(entry),"entry_sha256":files[entry],
                   "modules":sorted((str(p),h) for p,h in files.items()),
                   "module_count":len(files)}
print(json.dumps(results,indent=2))
