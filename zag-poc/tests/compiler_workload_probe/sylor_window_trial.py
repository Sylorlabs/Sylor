#!/usr/bin/env python3
"""Compare unchanged cursor and guarded rolling window on both code paths."""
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

MODES = ("cursor-legacy","window-legacy","cursor-region","window-region",
         "cursor-scalar","window-scalar","cursor-fast","window-fast")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("binaries",type=Path)
    p.add_argument("--cpu",type=int,required=True)
    p.add_argument("--csv",type=Path,required=True)
    a=p.parse_args()
    os.sched_setaffinity(0,{a.cpu})
    rng=random.Random(488165)
    def run(mode,kind,shape):
        start=time.perf_counter_ns()
        r=subprocess.run([a.binaries.resolve()/f"{mode}-{kind}",*map(str,shape)],
                         check=True,capture_output=True,timeout=30)
        t=time.perf_counter_ns()-start
        assert not r.stderr,(mode,shape,r.stderr)
        return t,r.stdout
    checked=[(3,3,1),(3,15,6),(13,3,2),(4,4,3),(7,7,4),(15,8,5)]
    checked += [(rng.randrange(3,60),rng.randrange(3,55),rng.randrange(1,24)) for _ in range(34)]
    for nx,ny,steps in checked:
        for seed in (False,True):
            want=replay(nx,ny,steps,seed)
            shape=[nx,ny,steps]+(["seed"] if seed else [])
            for mode in MODES:
                assert run(mode,"grid",shape)[1]==want,(mode,shape)
    print("80 independent grids x 8 native forms exact",flush=True)
    shapes=(("narrow",[3,1024,401]),("square",[256,256,200]),
            ("odd",[263,257,257]),("wide-seeded",[679,511,31,"seed"]))
    with a.csv.open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(("case","block","position","mode","ns","output_sha256"))
        for name,shape in shapes:
            want=run("cursor-scalar","perf",shape)[1]
            orders=[]
            for _ in range(2):
                order=list(MODES)
                rng.shuffle(order)
                rotations=[order[i:]+order[:i] for i in range(len(order))]
                rng.shuffle(rotations)
                orders.extend(rotations)
            rows=[]
            for block,order in enumerate(orders):
                row={}
                for i,mode in enumerate(order):
                    t,raw=run(mode,"perf",shape)
                    assert raw==want,(mode,shape)
                    row[mode]=t
                    w.writerow((name,block,i,mode,t,sha256(raw).hexdigest()))
                rows.append(row)
            f.flush()
            def pair(b,c):
                return round(statistics.median(r[b]/r[c] for r in rows),3)
            med=[round(statistics.median(r[m] for r in rows)/1e6,3) for m in MODES]
            print(name,med,"legacy gain",pair("cursor-legacy","window-legacy"),
                  "region gain",pair("cursor-region","window-region"),
                  "scalar C++ gain",pair("cursor-scalar","window-scalar"),
                  "matched scalar C++ lead",pair("window-region","window-scalar"),
                  "matched optimized C++ lead",pair("window-region","window-fast"),
                  "optimized cursor C++ lead",pair("window-region","cursor-fast"),
                  "region wins",sum(r["window-region"]<r["cursor-region"] for r in rows),flush=True)

if __name__=="__main__":
    main()
