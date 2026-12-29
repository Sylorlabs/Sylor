#!/usr/bin/env python3
"""Build exactly one matched fixture from retained pinned native sources."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import subprocess

HEAD="b287e04fe118595f577f877fae29f70bb87a8133"
SEED="498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef"
PINS={
 "std/csv.syl":"f85b6e7e0ef1da69acb34a6e252f7dc9932015198082718c6c48b5d5c51c1e0f",
 "std/list.syl":"002fb4dbf7bf302668ded758adac25c88dfca98b24b61f059e5a3cd9bf470608",
 "std/rt.syl":"c177d853c704b820b2301354425d64477f2d2b004eece1bee99c79ffd8bb90ec",
 "sylor.mod":"fafd4ad53afaa3bfcbfd2cab60f02d610e0f9c3940dcfbf72bd7226aaf3927b9"}
HERE=Path(__file__).resolve().parent
FLAGS=["tests/probe.syl","--strict","--no-cache","--no-zagd","--no-analyze","-o","csv-span"]
def sha(data):return sha256(data).hexdigest()
def require(ok,value):
    if not ok:raise RuntimeError(value)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("repo",type=Path);p.add_argument("work",type=Path);p.add_argument("--cpu",type=int,default=8)
    a=p.parse_args();repo,work=a.repo.resolve(),a.work.resolve()
    git=lambda *v:subprocess.check_output(["git","-C",repo,*v],text=True).strip()
    require(git("rev-parse","HEAD")==HEAD and not git("status","--porcelain","--untracked-files=no"),"not clean pin")
    require(not work.exists() and not work.is_relative_to(Path(git("rev-parse","--show-toplevel"))),"new external work required")
    seed=repo/"znc";require(sha(seed.read_bytes())==SEED,"wrong seed")
    mods={k:(repo/k).read_bytes() for k in PINS}
    require({k:sha(v) for k,v in mods.items()}==PINS,"wrong module bytes")
    (work/"tests").mkdir(parents=True);(work/"std").mkdir()
    for k,v in mods.items():(work/k).write_bytes(v)
    (work/"tests/probe.syl").write_bytes((HERE/"probe.syl").read_bytes())
    os.sched_setaffinity(0,{a.cpu})
    r=subprocess.run([str(seed),*FLAGS],cwd=work,timeout=45)
    raise SystemExit(r.returncode)

if __name__=="__main__":main()
