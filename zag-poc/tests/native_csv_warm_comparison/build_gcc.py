#!/usr/bin/env python3
"""Build C and C++ wrappers against the exact verified common source."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent
COMMON_SHA="c3852d6b24b5c427ee585aded1a2bd0ab3e370c96c657f6d0e5f2793a459d921"
FLAGS=["-O3","-march=native","-flto","-Wall","-Wextra","-Werror"]
ROLES={"c17":("gcc","c","c17"),"cpp20":("g++","c++","c++20")}
def sha(b):return sha256(b).hexdigest()

def main():
    p=argparse.ArgumentParser();p.add_argument("common",type=Path);p.add_argument("work",type=Path)
    p.add_argument("--cpu",type=int,default=8)
    a=p.parse_args();work=a.work.resolve()
    if work.exists() or work.is_relative_to(HERE):raise RuntimeError("fresh external work only")
    anchor=a.common.resolve().read_bytes()
    if sha(anchor)!=COMMON_SHA:raise RuntimeError("wrong previously verified common source")
    work.mkdir(parents=True);os.sched_setaffinity(0,{a.cpu})
    wrap=(HERE/"csv_clock.c").read_bytes()
    (work/"csv_clock.c").write_bytes(wrap);(work/"csv_common.c").write_bytes(anchor)
    report={"wrapper_sha256":sha(wrap),"common_sha256":sha(anchor),"images":{}}
    for label,(cc,lang,std) in ROLES.items():
        cmd=[cc,"-x",lang,f"-std={std}",*FLAGS,"csv_clock.c","-o","csv-clock-"+label]
        subprocess.run(cmd,check=True,cwd=work,timeout=30)
        ver=subprocess.check_output([cc,"-dumpfullversion"],text=True).strip()
        report["images"][label]={"compiler_version":ver,"command":cmd,
            "elf_sha256":sha((work/("csv-clock-"+label)).read_bytes())}
    (work/"build.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(json.dumps(report,sort_keys=True))

if __name__=="__main__":main()
