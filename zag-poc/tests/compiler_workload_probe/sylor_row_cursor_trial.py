"""Independent full-grid checks and matched C++ row-cursor timing."""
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

MODES=("indexed-sylor","wide-sylor","cursor-sylor","indexed-cpp","cursor-cpp")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("binaries",type=Path)
    p.add_argument("--cpu",type=int,required=True)
    p.add_argument("--csv",type=Path,required=True)
    args=p.parse_args()
    os.sched_setaffinity(0,{args.cpu})
    root=args.binaries.resolve()
    rng=random.Random(36951)
    def run(mode,kind,shape):
        plan,lang=mode.split("-")
        cmd=[root/f"{plan}-{kind}-{lang}",*map(str,shape)]
        start=time.perf_counter_ns()
        r=subprocess.run(cmd,stdin=subprocess.DEVNULL,capture_output=True,check=True,timeout=30)
        elapsed=time.perf_counter_ns()-start
        assert not r.stderr,(mode,shape,r.stderr)
        return elapsed,r.stdout
    shapes=[(3,3,1),(3,11,2),(13,3,3),(8,9,5),(7,7,2),(13,15,6)]
    shapes += [(rng.randrange(3,60),rng.randrange(3,55),rng.randrange(1,24)) for _ in range(34)]
    for nx,ny,steps in shapes:
        for seeded in (False,True):
            want=replay(nx,ny,steps,seeded)
            argv=[nx,ny,steps]+(["seed"] if seeded else [])
            for mode in MODES:
                assert run(mode,"grid",argv)[1]==want,(mode,argv)
    print("80 independently calculated full grids × 5 native forms exact",flush=True)
    with args.csv.open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(("case","block","position","mode","ns","output_sha256"))
        for name,shape in (("tiny",[8,9,5]),("square",[256,256,200]),
                           ("odd",[263,257,257]),("seeded-wide",[679,511,31,"seed"])):
            want=run("indexed-cpp","perf",shape)[1]
            for mode in MODES:
                assert run(mode,"perf",shape)[1]==want
            orders=[]
            for _ in range(5):
                perm=list(MODES)
                rng.shuffle(perm)
                rot=[perm[i:]+perm[:i] for i in range(len(perm))]
                rng.shuffle(rot)
                orders+=rot
            results=[]
            for block,order in enumerate(orders):
                measurements={}
                for pos,mode in enumerate(order):
                    ns,out=run(mode,"perf",shape)
                    assert out==want,(name,mode)
                    measurements[mode]=ns
                    w.writerow((name,block,pos,mode,ns,sha256(out).hexdigest()))
                results.append(measurements)
            f.flush()
            def ratio(x,y):
                return round(statistics.median(r[x]/r[y] for r in results),3)
            print(name,"medians-ms",[round(statistics.median(r[m] for r in results)/1e6,3) for m in MODES],
                  "S-wide",ratio("indexed-sylor","wide-sylor"),
                  "S-cursor",ratio("indexed-sylor","cursor-sylor"),
                  "C-cursor",ratio("indexed-cpp","cursor-cpp"),
                  "C-lead",ratio("cursor-sylor","cursor-cpp"),flush=True)


if __name__=="__main__":
    main()
