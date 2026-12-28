"""Independent bit-exact oracle, then same-algorithm paired timing."""
import argparse
import csv
from hashlib import sha256
import os
from pathlib import Path
import random
import statistics
import struct
import subprocess
import time


def replay(nx,ny,steps,seeded):
    a=[100.0 if y==0 else 25.0 if y==ny-1 else 50.0 if x==0 else 10.0 if x==nx-1 else 0.0
       for y in range(ny) for x in range(nx)]
    if seeded: a[ny//2*nx+nx//2]=1.25
    b=a.copy()
    for _ in range(steps):
        for y in range(1,ny-1):
            for x in range(1,nx-1):
                k=y*nx+x
                b[k]=0.5*a[k]+0.125*(((a[k-1]+a[k+1])+a[k-nx])+a[k+nx])
        a,b=b,a
    return struct.pack("<"+"d"*len(a),*a)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("binaries",type=Path)
    p.add_argument("--cpu",type=int,required=True)
    p.add_argument("--csv",type=Path,required=True)
    p.add_argument("--check-only",action="store_true")
    args=p.parse_args()
    os.sched_setaffinity(0,{args.cpu})
    root=args.binaries.resolve()
    rng=random.Random(98012)
    modes=("replay-sylor","cone-sylor","replay-cpp","cone-cpp")
    def run(mode,kind,shape):
        plan,lang=mode.split("-")
        argv=[root/f"{plan}-{kind}-{lang}",*map(str,shape)]
        t=time.perf_counter_ns()
        r=subprocess.run(argv,stdin=subprocess.DEVNULL,capture_output=True,check=True,timeout=45)
        t=time.perf_counter_ns()-t
        assert not r.stderr,r.stderr
        return t,r.stdout

    small=[(3,3,1),(3,9,2),(8,3,3),(8,8,3),(9,8,4),(8,9,5),(15,17,1),(15,17,7)]
    small += [(rng.randrange(3,42),rng.randrange(3,40),rng.randrange(1,30)) for _ in range(42)]
    for nx,ny,steps in small:
        for seed in (False,True):
            expect=replay(nx,ny,steps,seed)
            shape=[nx,ny,steps]+(["seed"] if seed else [])
            for mode in modes:
                assert run(mode,"grid",shape)[1]==expect,(mode,shape)
    unseed=replay(15,17,1,False)
    seeded=replay(15,17,1,True)
    assert unseed!=seeded
    # Force illegal cone use on the seeded grid. The central value would
    # remain at its old value rather than be updated to 0.625.
    illegal=bytearray(seeded)
    struct.pack_into("<d",illegal,(17//2*15+15//2)*8,1.25)
    assert illegal!=seeded
    print("oracle parity: 100 shape/state cases, all four native outputs",flush=True)
    if args.check_only: return

    cases=[("square-long",[256,256,200]),
           ("wide-local",[1024,1024,16]),
           ("odd-local",[679,511,31]),
           ("seeded-local",[679,511,31,"seed"])]
    with args.csv.open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(("scenario","pair","position","mode","ns","checksum_sha256"))
        for name,shape in cases:
            want=run("replay-cpp","perf",shape)[1]
            for mode in modes:
                assert run(mode,"perf",shape)[1]==want
            from itertools import permutations
            orders=list(permutations(modes))
            rng.shuffle(orders)
            # 24 orders mean each mode occurs six times in each position.
            ratios=[]
            for pair,order in enumerate(orders):
                times={}
                for position,mode in enumerate(order):
                    ns,out=run(mode,"perf",shape)
                    assert out==want,(shape,mode,out)
                    times[mode]=ns
                    w.writerow((name,pair,position,mode,ns,sha256(out).hexdigest()))
                ratios.append([times["replay-sylor"]/times["cone-sylor"],
                               times["replay-cpp"]/times["cone-cpp"],
                               times["cone-sylor"]/times["cone-cpp"]])
            f.flush()
            print(name,"sylor_speedup cpp_speedup cpp_lead_with_same_plan",
                  [round(statistics.median(z),3) for z in zip(*ratios)],flush=True)


if __name__=="__main__":
    main()
