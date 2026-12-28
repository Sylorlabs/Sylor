#!/usr/bin/env python3
"""End-to-end guarded Jacobi check and native timings, preserving exact plan."""
import argparse
import csv
from hashlib import sha256
import os
from pathlib import Path
import random
import statistics
import subprocess
import time
from sylor_stencil_cone_trial import replay

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("window",type=Path)
    p.add_argument("carry",type=Path)
    p.add_argument("--cpu",type=int,required=True)
    p.add_argument("--csv",type=Path,required=True)
    a=p.parse_args()
    os.sched_setaffinity(0,{a.cpu})
    rng=random.Random(38832332)
    modes=("cursor-region","window-region","carry","window-scalar","cursor-fast")
    def run(m,kind,argv):
        exe=(a.carry if m=="carry" else a.window)/f"{m}-{kind}"
        start=time.perf_counter_ns()
        r=subprocess.run([exe.resolve(),*map(str,argv)],capture_output=True,check=True,timeout=30)
        dt=time.perf_counter_ns()-start
        assert not r.stderr,(m,argv)
        return dt,r.stdout
    shapes=[(3,3,1),(3,13,9),(9,3,8),(4,3,2),(4,4,7),(5,7,4)]
    shapes += [(rng.randrange(3,64),rng.randrange(3,57),rng.randrange(1,25)) for _ in range(44)]
    for nx,ny,steps in shapes:
        for seed in (False,True):
            argv=[nx,ny,steps]+(["seed"] if seed else [])
            want=replay(nx,ny,steps,seed)
            for m in modes:
                assert run(m,"grid",argv)[1]==want,(m,argv)
    print("100 independent full grids x 5 native forms exact",flush=True)
    with a.csv.open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(("case","block","position","mode","ns","output_sha256"))
        for name,argv in (("narrow",[3,1024,401]),("square",[256,256,200]),
                          ("odd",[263,257,257]),("seeded",[679,511,31,"seed"])):
            want=run("cursor-fast","perf",argv)[1]
            orders=[]
            for _ in range(4):
                order=list(modes)
                rng.shuffle(order)
                rot=[order[i:]+order[:i] for i in range(len(order))]
                rng.shuffle(rot)
                orders.extend(rot)
            rows=[]
            for block,order in enumerate(orders):
                row={}
                for pos,m in enumerate(order):
                    t,raw=run(m,"perf",argv)
                    assert raw==want,(m,argv)
                    row[m]=t
                    w.writerow((name,block,pos,m,t,sha256(raw).hexdigest()))
                rows.append(row)
            f.flush()
            def pair(x,y): return round(statistics.median(r[x]/r[y] for r in rows),3)
            print(name,[round(statistics.median(r[m] for r in rows)/1e6,3) for m in modes],
                  "vs window",pair("window-region","carry"),"vs cursor",pair("cursor-region","carry"),
                  "same-plan C++ scalar lead",pair("carry","window-scalar"),
                  "ordinary optimized C++ lead",pair("carry","cursor-fast"),
                  "vs window wins",sum(r["carry"]<r["window-region"] for r in rows),flush=True)
if __name__=="__main__":
    main()
