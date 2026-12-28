"""Size × active type-use pilot for choosing (not validating) a cutoff."""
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


def source(count, active, flavor):
    # Three variants all return 42; each prefix has exactly count declarations.
    # No imports or generic expansion; function declarations are unique.
    lines = ["struct Cell { a:i32,b:i32 }","union Packet { p:Cell,n:i32 }"]
    for i in range(active):
        lines.append(f"fn active{i}(x:Packet)i32{{switch(x){{.p=>|c|{{return c.*.a+c.*.b;}} .n=>|n|{{return n;}}}} return 0;}}")
    for i in range(count-len(lines)-1):
        if flavor=="type-dense":
            lines.append(f"struct Extra{i} {{ x:i32 }}")
        else:
            lines.append(f"fn idle{i}(x:i32)i32{{return x+{i};}}")
    # Call every generated typed function so the program also checks dispatch.
    terms="+".join(f"active{i}(Packet{{.n=0}})" for i in range(active))
    lines.append("fn main()i32{return 42"+("+"+terms if terms else "")+";}")
    assert len(lines)==count
    return "\n".join(lines)+"\n"


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline",type=Path)
    p.add_argument("compact",type=Path)
    p.add_argument("--cpu",type=int,required=True)
    p.add_argument("--csv",type=Path,required=True)
    args=p.parse_args()
    drivers={name:getattr(args,name).resolve() for name in ("baseline","compact")}
    os.sched_setaffinity(0,{args.cpu})
    rng=random.Random(198)
    with tempfile.TemporaryDirectory() as temp,args.csv.open("w",newline="") as f:
        tmp=Path(temp)
        inp,out=tmp/"input.zag",tmp/"output"
        w=csv.writer(f,lineterminator="\n")
        w.writerow(("declarations","flavor","active","pair","first","baseline_ns","compact_ns"))
        for count in (16,48,96,192,384):
            for flavor,active in (("sparse",1),("active",count//3),("type-dense",count//3)):
                inp.write_text(source(count,active,flavor))
                def run(mode):
                    subprocess.run([drivers[mode],inp,out,"owned"],cwd=ROOT,check=True,
                                   capture_output=True,timeout=30)
                run("baseline")
                elf=out.read_bytes()
                run("compact")
                assert elf==out.read_bytes()
                assert subprocess.run([out],check=False,capture_output=True,timeout=5).returncode==42
                orders=["baseline"]*5+["compact"]*5
                rng.shuffle(orders)
                ratios=[]
                for pair,first in enumerate(orders):
                    ms={}
                    for mode in (first,"baseline" if first=="compact" else "compact"):
                        t=time.perf_counter_ns()
                        for _ in range(6):
                            run(mode)
                        ms[mode]=time.perf_counter_ns()-t
                    w.writerow((count,flavor,active,pair,first,ms["baseline"],ms["compact"]))
                    ratios.append(ms["compact"]/ms["baseline"])
                f.flush()
                print(count,flavor,round(statistics.median(ratios),4),flush=True)


if __name__=="__main__":
    main()
