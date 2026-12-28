"""End-to-end tiny-input non-regression with randomized paired blocks."""
import argparse
import csv
import os
from pathlib import Path
import random
import statistics
import subprocess
import tempfile
import time

from phase_trace import ROOT

SOURCES = {
    "no-type":"fn main() i32 { return 42; }",
    "scalar":"fn f(x:i64)i64{return (x*7+2)/3;} fn main()i32{return f(18) as i32;}",
    "struct":"struct Pair { a:i32,b:i32 } fn main()i32{let p:Pair=Pair{.a=15,.b=27};return p.a+p.b;}",
    "mixed":"""struct Pair { a:i32,b:i32 }
union Payload { p:Pair, v:i32 }
fn value(p:Payload)i32{switch(p){.p=>|q|{return q.*.a+q.*.b;} .v=>|v|{return v;}} return 0;}
fn main()i32{return value(Payload{.p=Pair{.a=11,.b=20}})+value(Payload{.v=11});}""",
}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline",type=Path)
    p.add_argument("compact",type=Path)
    p.add_argument("--cpu",type=int,required=True)
    p.add_argument("--csv",type=Path,required=True)
    p.add_argument("--balanced",action="store_true",help="use 16 pairs of each order and stratified resampling")
    args=p.parse_args()
    drivers={k:getattr(args,k).resolve() for k in ("baseline","compact")}
    os.sched_setaffinity(0,{args.cpu})
    rng=random.Random(52524)
    # 32 independently ordered blocks of 32 compiles per mode and file.
    # Predeclared gate: one-sided 95% bootstrap upper bound of median
    # paired block ratio must be <= 1.0 for every case (no slack).
    blocks,runs=32,32
    with tempfile.TemporaryDirectory() as tmp,args.csv.open("w",newline="") as f:
        d=Path(tmp)
        out=d/"out"
        w=csv.writer(f,lineterminator="\n")
        w.writerow(("input","pair","first","baseline_ns","compact_ns"))
        for name,source in SOURCES.items():
            src=d/(name+".zag")
            src.write_text(source+"\n")
            argv={k:[driver,src,out,"owned"] for k,driver in drivers.items()}
            def one(k):
                subprocess.run(argv[k],cwd=ROOT,check=True,stdout=subprocess.DEVNULL,
                               stderr=subprocess.PIPE,timeout=10)
            refs={}
            for k in drivers:
                one(k)
                refs[k]=out.read_bytes()
                q=subprocess.run([out],capture_output=True,timeout=10)
                assert (q.returncode,q.stdout,q.stderr)==(42,b"",b""),(name,k,q)
            assert refs["baseline"]==refs["compact"]
            ratios=[]
            balanced=["baseline"]*(blocks//2)+["compact"]*(blocks//2)
            if args.balanced: rng.shuffle(balanced)
            for pair in range(-2,blocks):
                order=list(drivers)
                if args.balanced and pair>=0:
                    if balanced[pair]=="compact": order.reverse()
                else: rng.shuffle(order)
                elapsed={}
                for k in order:
                    start=time.perf_counter_ns()
                    for _ in range(runs):
                        one(k)
                    elapsed[k]=time.perf_counter_ns()-start
                if pair>=0:
                    w.writerow((name,pair,order[0],elapsed["baseline"],elapsed["compact"]))
                    ratios.append(elapsed["compact"]/elapsed["baseline"])
            if args.balanced:
                ab=[r for r,k in zip(ratios,balanced) if k=="baseline"]
                ba=[r for r,k in zip(ratios,balanced) if k=="compact"]
                sampled=sorted(statistics.median(rng.choices(ab,k=len(ab))+rng.choices(ba,k=len(ba)))
                               for _ in range(10000))
            else:
                sampled=sorted(statistics.median(rng.choices(ratios,k=blocks)) for _ in range(10000))
            upper=sampled[9499]
            print(name,"median ratio",round(statistics.median(ratios),5),
                  "upper95",round(upper,5),"gate",upper<=1,
                  "wins",sum(x<1 for x in ratios),"/",blocks,flush=True)


if __name__=="__main__":
    main()
