#!/usr/bin/env python3
"""Reproduce the bounded native seed build in a new external directory."""
import argparse
import os
import subprocess
from pathlib import Path
from generate import HEAD,PINS,SEED,generate,require,sha


def main():
    p=argparse.ArgumentParser()
    p.add_argument("repo",type=Path);p.add_argument("work",type=Path);p.add_argument("--cpu",type=int,default=2)
    a=p.parse_args();repo,work=a.repo.resolve(),a.work.resolve()
    git=lambda *v:subprocess.check_output(["git","-C",repo,*v],text=True).strip()
    require(git("rev-parse","HEAD")==HEAD and not git("status","--porcelain","--untracked-files=no"),"not clean pin")
    require(not work.exists() and not work.is_relative_to(Path(git("rev-parse","--show-toplevel"))),"new external work required")
    seed=repo/"znc"
    require(sha(seed.read_bytes())==SEED,"wrong seed")
    mods={k:(repo/k).read_bytes() for k in PINS}
    generated=generate(mods,Path(__file__).with_name("harness.syl").read_bytes())
    (work/"tests").mkdir(parents=True)
    (work/"std").mkdir()
    for k,v in mods.items(): (work/k).write_bytes(v)
    (work/"tests/probe.syl").write_bytes(generated)
    os.sched_setaffinity(0,{a.cpu})
    r=subprocess.run([str(seed),"tests/probe.syl","--strict","--no-cache","--no-zagd","--no-analyze","-o","csv-view"],
                     cwd=work,timeout=45)
    raise SystemExit(r.returncode)


if __name__=="__main__": main()
