#!/usr/bin/env python3
"""Actual qualified utils import and independent no-speculation controls."""
import argparse
from collections import Counter
import hashlib
from itertools import product
import json
import os
from pathlib import Path
import random
import struct
import subprocess

HERE=Path(__file__).resolve().parent
PIN="b287e04fe118595f577f877fae29f70bb87a8133"
SEED="498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef"
PINS={"examples/utils.syl":"4bff9678dc0ce2e0e4a5669a3babf2435f246bc3668abdaf9a4f958ff1ac8ee1",
      "std/rt.syl":"c177d853c704b820b2301354425d64477f2d2b004eece1bee99c79ffd8bb90ec",
      "sylor.mod":"fafd4ad53afaa3bfcbfd2cab60f02d610e0f9c3940dcfbf72bd7226aaf3927b9"}
MN,MX=-(1<<31),(1<<31)-1
WMIN,WMAX=-(1<<63),(1<<63)-1


def require(ok,why):
    if not ok:raise RuntimeError(why)


def sha(b):return hashlib.sha256(b).hexdigest()


def ordered(v,lo,hi):
    # Reference is first matching guard, not a min/max factorization.
    if v<lo:return lo
    if v>hi:return hi
    return v


def candidate(v,lo,hi):
    upper=hi if v>hi else v
    return lo if v<lo else upper


def rank_orders(n):
    return sorted({tuple(sorted(set(t)).index(x) for x in t) for t in product(range(n),repeat=n)})


def evidence_cases():
    three,four=rank_orders(3),rank_orders(4)
    require(len(three)==13 and len(four)==75,"weak order partition")
    bad=[]
    for v,lo,hi in three:
        require(ordered(v,lo,hi)==candidate(v,lo,hi),(v,lo,hi))
        old=max(lo,min(v,hi))
        if ordered(v,lo,hi)!=old:
            bad.append({"order":[v,lo,hi],"pinned_expected":ordered(v,lo,hi),"older_contract":old})
    require(bad and ordered(7,7,2)==2 and ordered(9,7,2)==2,"inverted controls")
    records=[]
    def record(kind,ins,want,d=0,payload=(0,0,0,0)):
        a,b,c=ins
        records.append(((kind,a,b,c,d,*payload),want))
    endpoints=(MN,MN+1,-257,-1,0,1,256,MX-1,MX)
    nums=list(product(endpoints,repeat=3))
    nums += [(7,7,2),(9,7,2),(6,7,2),(2,7,2),(MN,MX,MN)]
    rng=random.Random(880319)
    nums += [tuple(rng.randint(MN,MX) for _ in range(3)) for _ in range(1536)]
    # True seeded full-width inputs, never rely on narrowed literal syntax.
    for t in nums:
        require(candidate(*t)==ordered(*t),t)
        record(0,t,(ordered(*t),)*2)
    # Every weak order on the original compare inputs, and live/no-effect
    # predecessors including the early return that would suppress a trap.
    for ranks in three:
        t=tuple((-10,-3,29)[i] for i in ranks)
        v,lo,hi=t
        active=(not v<lo) and v>hi
        record(1,t,(ordered(*t),732 if active else 731))
        if not active:
            record(1,t,(ordered(*t),731),d=1)
            record(2,t,(ordered(*t),),d=0)
        else:
            record(2,t,(abs(hi)//3*(-1 if hi<0 else 1),),d=3)
    # INT_MIN / -1 is an exceptional signed-width boundary; the first
    # return suppresses the entire arm. Do not execute eager mutants.
    record(2,(MN,MX,MN),(MX,),d=-1)
    record(2,(-9,6,-11),(6,),d=0)
    record(1,(MN,MX,MN),(MX,731),d=1)
    record(1,(9,7,2),(2,732))
    record(1,(7,7,2),(2,732))

    glyphs=(MN,-17,19,MX)
    for ranks in four:
        a,b,c,d=(glyphs[i] for i in ranks)
        # Values on ties are numerically equal; payloads distinguish which
        # input the lowering picked and catch silent >32-bit truncation.
        for payload in ((WMIN,1<<40,-(1<<45),WMAX),(WMAX,2,-(1<<62),WMIN)):
            first=min(range(4),key=lambda i:(ranks[i],i))
            record(3,(a,b,c),(payload[first],),d=d,payload=payload)
    return records,bad


def main():
    p=argparse.ArgumentParser()
    p.add_argument("repo",type=Path);p.add_argument("work",type=Path);p.add_argument("--cpu",type=int,default=2);p.add_argument("--existing",action="store_true")
    a=p.parse_args();repo,work=a.repo.resolve(),a.work.resolve()
    git=lambda *q:subprocess.check_output(["git","-C",repo,*q],text=True).strip()
    require(git("rev-parse","HEAD")==PIN and not git("status","--porcelain","--untracked-files=no"),"clean pinned source required")
    require(work.exists()==a.existing and not work.is_relative_to(Path(git("rev-parse","--show-toplevel"))),"output dir mismatch")
    seed=repo/"znc"
    require(sha(seed.read_bytes())==SEED,"wrong seed")
    deps={k:(repo/k).read_bytes() for k in PINS}
    require({k:sha(v) for k,v in deps.items()}==PINS,"import drift")
    src=(HERE/"fixture.syl").read_bytes()
    os.sched_setaffinity(0,{a.cpu})
    command=["tests/probe.syl","--strict","--no-cache","--no-zagd","--no-analyze","-o","probe"]
    if a.existing:
        require((work/"tests/probe.syl").read_bytes()==src and all((work/k).read_bytes()==v for k,v in deps.items()),
                "existing build-input bytes differ")
    else:
        (work/"tests").mkdir(parents=True)
        for k,v in deps.items():
            (work/k).parent.mkdir(parents=True,exist_ok=True);(work/k).write_bytes(v)
        (work/"tests/probe.syl").write_bytes(src)
        p=subprocess.run([str(seed),*command],cwd=work,capture_output=True,timeout=40)
        require(p.returncode==0,(p.stdout,p.stderr))
    records,bad=evidence_cases()
    cases={}
    for kind,name in enumerate(("ordered_clamp","guarded_effect","guarded_divide","rank_payload")):
        subset=[(row,w) for row,w in records if row[0]==kind]
        raw=b"".join(struct.pack("<9q",*row) for row,_ in subset)
        want=b"".join(f"{x}\n".encode() for _,xs in subset for x in xs)
        (work/"cases.bin").write_bytes(raw)
        actual=subprocess.run([str(work/"probe"),"cases.bin"],cwd=work,capture_output=True,timeout=15)
        if (actual.returncode,actual.stdout,actual.stderr)!=(0,want,b""):
            both=list(zip(actual.stdout.splitlines(),want.splitlines()))
            i=next((i for i,(seen,exp) in enumerate(both) if seen!=exp),len(both))
            raise RuntimeError((name,i,both[i:i+5],actual.returncode,actual.stderr))
        cases[name]={"records":len(subset),"checked_result_words":sum(len(v) for _,v in subset),"input_sha256":sha(raw),
                     "output_sha256":sha(want)}
    report={"pin":PIN,"seed_sha256":SEED,"import_shas":PINS,"source_sha256":sha(src),
      "elf_sha256":sha((work/"probe").read_bytes()),"compile_command":["znc",*command],
      "three_signed_weak_orders":13,"four_rank_weak_orders":75,"prior_minmax_inverted_order_falsifiers":bad,
      "cases":cases,"unsafe_speculation_tests_not_executed":True}
    print(json.dumps(report,sort_keys=True,indent=2))


if __name__=="__main__":main()
