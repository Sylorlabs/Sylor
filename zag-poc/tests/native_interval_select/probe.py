#!/usr/bin/env python3
"""Matched stock CLI, proved scratch target and GCC C/C++ tests, without timing."""
import argparse
from collections import Counter
from itertools import product
import json
import os
import random
import re
import struct
import subprocess
from pathlib import Path
from prove import HERE,PIN,RT,SEED,PLAN,assembly,independent,negative_controls,prove,require,sha


def main():
    p=argparse.ArgumentParser()
    p.add_argument("repo",type=Path);p.add_argument("work",type=Path)
    p.add_argument("--cpu",type=int,default=2)
    a=p.parse_args();root,work=a.repo.resolve(),a.work.resolve()
    git=lambda *q:subprocess.check_output(["git","-C",root,*q],text=True).strip()
    require(git("rev-parse","HEAD")==PIN and not git("status","--porcelain","--untracked-files=no"),"not clean pinned repo")
    znc=root/"znc";rt=(root/"std/rt.syl").read_bytes()
    require(sha(znc.read_bytes())==SEED and sha(rt)==RT,"bad seed/import")
    require(not work.exists() and not work.is_relative_to(Path(git("rev-parse","--show-toplevel"))),"fresh external scratch")
    os.sched_setaffinity(0,{a.cpu})
    source=(HERE/"clip.syl").read_bytes()
    asm=assembly(source,PLAN)
    report={"pin":PIN,"seed_sha256":SEED,"rt_sha256":RT,"signed_weak_orders":prove(source,PLAN),
            "source_refusals":negative_controls(source),"scope":"isolated x86-64 SysV LP64 target; no metrics timing",
            "source_sha256":sha(source),"assembly_sha256":sha(asm)}
    (work/"std").mkdir(parents=True);(work/"tests").mkdir()
    (work/"std/rt.syl").write_bytes(rt)
    (work/"clip.S").write_bytes(asm)
    (work/"tests/probe.syl").write_bytes(b'@import("../std/rt.syl")\n\n'+source+b"\n"+(HERE/"driver.syl").read_bytes())
    builds=[]
    def run(cmd,want=0):
        r=subprocess.run(cmd,cwd=work,capture_output=True,timeout=35)
        require(r.returncode==want,(cmd,r.returncode,r.stdout[:1024],r.stderr[:1024]))
        return r
    def compile(cmd):
        builds.append([Path(x).name if "/" in str(x) else x for x in map(str,cmd)])
        return run(cmd)
    compile([znc,"tests/probe.syl","--strict","--no-cache","--no-zagd","--no-analyze","-o","stock"])
    view=run([znc,"view","tests/probe.syl","--level","native","--no-zagd","--no-analyze","--no-foreground-cache"])
    (work/"native.view").write_bytes(view.stdout)
    compile(["gcc","-std=c17","-O3","-march=native","-c",HERE/"driver.c","-o","driver.o"])
    compile(["gcc","-c","clip.S","-o","selected.o"])
    compile(["gcc","driver.o","selected.o","-o","selected"])
    for cc,lang,std,stem in (("gcc","c","c17","gcc-c"),("g++","c++","c++20","gcc-cpp")):
        compile([cc,"-std="+std,"-x",lang,"-O3","-march=native","-c",HERE/"clip.c","-o",stem+".o"])
        compile(["gcc","driver.o",stem+".o","-o",stem])
    report["build_commands"]=builds
    names=("stock","selected","gcc-c","gcc-cpp")
    report["images"]={k:sha((work/k).read_bytes()) for k in names}
    values=(-(1<<63),-(1<<63)+1,-(1<<32),-17,-1,0,1,17,(1<<31),(1<<32),(1<<63)-2,(1<<63)-1)
    exhaustive=list(product(values,repeat=4))
    rng=random.Random(20261229)
    randoms=[tuple(rng.randrange(-(1<<63),1<<63) for _ in range(4)) for _ in range(4096)]
    rows={"signed-boundaries":exhaustive,"runtime-mixed":randoms}
    # Null is a legal inactive pointer in this closed interface; a valid hit
    # requires two writable i64 words. Never pass null on actual hit.
    inactive=[r for r in exhaustive if independent(r)[0]!=1]
    cases={}
    for label,samples in [*rows.items(),("null-only-inactive",inactive)]:
        flag=int(label=="null-only-inactive")
        raw=b"".join(struct.pack("<qqqqq",*row,flag) for row in samples)
        want=b"".join(("%d\n%d\n%d\n"%independent(row)).encode() for row in samples)
        (work/"data.bin").write_bytes(raw)
        for name in names:
            result=run([work/name,"data.bin"])
            require(result.stdout==want and not result.stderr,(label,name,"first mismatching run"))
        distinctions=Counter(independent(r)[0] for r in samples)
        cases[label]={"count":len(samples),"statuses":dict(distinctions),"exact_output_sha256":sha(want),
                      "input_sha256":sha(raw)}
    report["input_cases"]=cases
    report["exact_observations"]=4*sum(len(v) for v in [*rows.values(),inactive])
    for stem in ("selected","gcc-c","gcc-cpp"):
        run(["objcopy","--dump-section",f".text={stem}.text",stem+".o"])
        (work/(stem+".asm")).write_bytes(run(["objdump","-d","-Mintel",stem+".o"]).stdout)
    report["gcc_c_cpp_kernel_bytes_identical"]=(work/"gcc-c.text").read_bytes()==(work/"gcc-cpp.text").read_bytes()
    report["kernel_code"]={}
    for stem in ("selected","gcc-c","gcc-cpp"):
        text=(work/(stem+".text")).read_bytes()
        dis=(work/(stem+".asm")).read_text()
        names2=re.findall(r"^[ \t]*[0-9a-f]+:\s+(?:[0-9a-f]{2}\s+)+\t([a-z][a-z0-9]+)",dis,re.M)
        hist=Counter(names2)
        require(hist["cmp"]==5 and sum(v for k,v in hist.items() if k.startswith("cmov"))==2 and
                not (hist["push"] or hist["pop"] or hist["call"]),("unexpected selected machine",stem,hist))
        report["kernel_code"][stem]={"raw_text_sha256":sha(text),"bytes":len(text),"ops":dict(hist)}
    print(json.dumps(report,sort_keys=True,indent=2))


if __name__=="__main__":main()
