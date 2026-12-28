"""Measure same-algorithm current-source width selection vs exact legacy."""
import argparse
import csv
from itertools import permutations
from hashlib import sha256
import os
from pathlib import Path
import random
import statistics
import subprocess
import time

from sylor_runtime_scorecard import ray


def wrap(x):
    return (x+2**31)%2**32-2**31


def oracle(a,b):
    y=wrap(a*33+b-100)
    x=-(abs(y)//3) if y<0 else wrap(y+777)
    return f"{2*(b if x>0 else x)+x}\n".encode()


def main():
    p=argparse.ArgumentParser()
    p.add_argument("binaries",type=Path)
    p.add_argument("--cpu",type=int,required=True)
    p.add_argument("--csv",type=Path,required=True)
    args=p.parse_args()
    os.sched_setaffinity(0,{args.cpu})
    d=args.binaries.resolve()
    rng=random.Random(10592)
    def run(case,mode,argv,want):
        st=time.perf_counter_ns()
        r=subprocess.run([d/f"{case}-{mode}",*map(str,argv)],stdin=subprocess.DEVNULL,
                         capture_output=True,check=True,timeout=30)
        elapsed=time.perf_counter_ns()-st
        assert not r.stderr and r.stdout==want,(case,mode,argv,r,want)
        return elapsed
    cases=[(a,b) for a in (-(2**31),-2147483647,-1,0,1,2147483646,2147483647)
           for b in (-(2**31),-2,0,2,2147483647)]
    cases += [(rng.randrange(-2**31,2**31),rng.randrange(-2**31,2**31)) for _ in range(65)]
    for a,b in cases:
        for mode in ("legacy","short"):
            run("holdout",mode,(a,b),oracle(a,b))
    print("100 independent signed wrap/divide/widen/call/index oracles exact",flush=True)
    with args.csv.open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(("case","pair","order","legacy_ns","short_ns","ref_ns","output_sha256"))
        for name,case,argv,want in (
            ("loop","loop",(),b"14333703\n"),
            ("ray","ray",("--bench",32),ray(32)),
            ("stencil-square","stencil",(256,256,200),
             b"ok nx=256 ny=256 steps=200 center_u6=0 checksum=3224156537\n"),
            ("stencil-odd","stencil",(263,257,257),
             b"ok nx=263 ny=257 steps=257 center_u6=0 checksum=444840384\n"),
        ):
            modes=("legacy","short","ref")
            for mode in modes:
                run(case,mode,argv,want)
            orders=list(permutations(modes))*4
            rng.shuffle(orders)
            rows=[]
            for i,order in enumerate(orders):
                times={mode:run(case,mode,argv,want) for mode in order}
                row=tuple(times[k] for k in modes)
                w.writerow((name,i,"/".join(order),*row,sha256(want).hexdigest()))
                rows.append(row)
            f.flush()
            print(name,[round(statistics.median(x)/1e6,3) for x in zip(*rows)],
                  "paired speedup",round(statistics.median(x/y for x,y,_ in rows),3),
                  "short vs reference",round(statistics.median(y/z for _,y,z in rows),3),flush=True)


if __name__=="__main__":
    main()
