#!/usr/bin/env python3
"""Prep pinned actual-Node baseline tests, optionally exact parser-mark census."""
import argparse, hashlib, os, shutil, subprocess
from pathlib import Path

ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument("root",type=Path)
ap.add_argument("out",type=Path)
ap.add_argument("--volume",action="store_true")
a=ap.parse_args()
root,out=(x.resolve() for x in (a.root,a.out))
path=Path(__file__).resolve().parent
assert subprocess.check_output(["git","-C",root,"rev-parse","HEAD"],text=True).strip()=="b287e04fe118595f577f877fae29f70bb87a8133"
assert not subprocess.check_output(["git","-C",root,"status","--porcelain","--untracked-files=no"],text=True).strip()
assert not out.exists() and not out.is_relative_to(root) and not root.is_relative_to(out)
pins = {
    "selfhost/ast.syl": "9038416f9aa743192404056ccfddb9077f7030bd6a79e709be80c018657be4a7",
    "selfhost/parse.syl": "25d2dab0bdeb18129939468292d6f3b70b93aaf0327355be79f461e1630afdf8",
    "selfhost/native/ncodegen_layout.syl": "2c03b478502bd7d2f9caaf7f5c97fd5af381c83dde8ea81b5d17b5aab505775a",
}
for f,h in pins.items():
    assert hashlib.sha256((root/f).read_bytes()).hexdigest()==h,f
    print(h, f)
out.mkdir(parents=True)
exact=(root/"selfhost/native/ncodegen_layout.syl").read_text().split("fn cg_find_struct(",1)[1].split("\n// Field index",1)[0]
canon=os.path.relpath(root/"selfhost/ast.syl",out)
for name in ("tag-baseline.syl","struct-baseline.syl"):
    s=(path/name).read_text()
    assert s.count('PINNED_AST')==1
    assert name!="struct-baseline.syl" or "fn cg_find_struct("+exact in s
    (out/name).write_text(s.replace('PINNED_AST',canon))
if a.volume:
    v=out/"volume"
    v.mkdir()
    for sub in ("selfhost","std"):
        shutil.copytree(root/sub,v/sub,ignore=shutil.ignore_patterns(".zag-cache",".zagd",".zagd.semantic-ready","*.out","*.elf","*.o"))
    shutil.copy2(root/"sylor.mod",v)
    def rewrite(file,key,new):
        p=v/"selfhost"/file
        s=p.read_text()
        assert s.count(key)==1
        p.write_text(s.replace(key,new,1))
    key="struct NodeOrigin {"
    rewrite("ast.syl",key,key+"\n    probe_direct_mark:i32,")
    key=".stable_id=node_origin_stable_id(p.*.origin,span.start,span.end,node_code(node)),.exact=span_exact}"
    rewrite("parse.syl",key,key[:-1]+",.probe_direct_mark=1}")
    shutil.copy2(path/"volume.syl",v/"selfhost/probe_node_volume.syl")
