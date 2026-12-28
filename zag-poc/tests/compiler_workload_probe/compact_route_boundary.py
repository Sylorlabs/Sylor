"""Frozen 384-declaration route boundary using held-out program shapes."""
import argparse
import csv
from hashlib import sha256
import os
from pathlib import Path
import random
import statistics
import subprocess
import tempfile
import time

from phase_trace import ROOT


def source(count, shape):
    lines = []
    if shape == "scalar":
        lines += ["fn f(q:i32)i32{return q+2;}"]
        calls = ["f(40)"]
        expected = 42
    elif shape == "sparse":
        lines += ["struct Tile { p:i32,q:i32 }",
                  "fn pick(t:Tile)i32{return t.p-t.q;}"]
        calls = ["pick(Tile{.p=43,.q=1})"]
        expected = 42
    else:
        calls=[]
        expected=0
        for i in range(31):
            lines += [f"struct T{i} {{ n:i32 }}",f"union V{i} {{ small:i32,big:T{i} }}",
                      f"fn read{i}(x:V{i})i32{{switch(x){{.small=>|v|{{return v;}} "
                      f".big=>|v|{{return v.*.n+{i};}}}} return 0;}}"]
            calls.extend((f"read{i}(V{i}{{.small={2*i}}})",f"read{i}(V{i}{{.big=T{i}{{.n=3}}}})"))
            expected += 3*i+3
    for i in range(count-len(lines)-1):
        lines += [f"fn filler{i}(x:i32)i32{{return x-{i};}}"]
    lines += ["fn main()i32{print_i32("+ "+".join(calls)+");return 0;}"]
    assert len(lines)==count
    return "\n".join(lines)+"\n",f"{expected}\n".encode()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline",type=Path)
    p.add_argument("route",type=Path)
    p.add_argument("--cpu",type=int,required=True)
    p.add_argument("--csv",type=Path,required=True)
    args=p.parse_args()
    drivers={k:getattr(args,k).resolve() for k in ("baseline","route")}
    os.sched_setaffinity(0,{args.cpu})
    rng=random.Random(4736)
    cases=[(n,s) for n in (383,384,385) for s in ("scalar","sparse","mixed")]
    rng.shuffle(cases)
    with tempfile.TemporaryDirectory() as temp,args.csv.open("w",newline="") as f:
        d=Path(temp)
        inp,out=d/"input.zag",d/"output"
        w=csv.writer(f,lineterminator="\n")
        w.writerow(("decls","shape","pair","first","baseline_ns","route_ns","elf_sha256"))
        for count,shape in cases:
            src,want=source(count,shape)
            inp.write_text(src)
            def run(k):
                subprocess.run([drivers[k],inp,out,"owned"],cwd=ROOT,check=True,
                               capture_output=True,timeout=45)
            run("baseline")
            elf=out.read_bytes()
            run("route")
            assert out.read_bytes()==elf
            r=subprocess.run([out],capture_output=True,check=True,timeout=5)
            assert r.stdout==want and not r.stderr,(count,shape,r,want)
            orders=["baseline","route"]*3
            rng.shuffle(orders)
            ratios=[]
            for pair,first in enumerate(orders):
                times={}
                for k in (first,"baseline" if first=="route" else "route"):
                    start=time.perf_counter_ns()
                    for _ in range(3):
                        run(k)
                    times[k]=time.perf_counter_ns()-start
                ratios.append(times["route"]/times["baseline"])
                w.writerow((count,shape,pair,first,times["baseline"],times["route"],sha256(elf).hexdigest()))
            f.flush()
            print(count,shape,round(statistics.median(ratios),4),flush=True)


if __name__=="__main__":
    main()
