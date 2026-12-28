"""Standalone runtime comparison, excluding compilation. Linux x86-64."""
import argparse
import csv
from hashlib import sha256
import os
from pathlib import Path
import random
import statistics
import subprocess
import time

RAY_GOLDEN={1:(3395,150732844647733),4:(13614,257870711793146),
            16:(54989,269135627447925),32:(109993,44920340713474)}


def ray(frames):
    hits,total=RAY_GOLDEN[frames]
    return f"WORKLOAD=ray_tracer HITS={hits} CHECKSUM={total} RAYS={frames*16384} VERIFIED=1\n".encode()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("binaries",type=Path)
    p.add_argument("--cpu",type=int,required=True)
    p.add_argument("--csv",type=Path,required=True)
    args=p.parse_args()
    binaries=args.binaries.resolve()
    os.sched_setaffinity(0,{args.cpu})
    rng=random.Random(287)
    def run(program,mode,argv):
        suffix="checked" if mode=="sylor" else "ref"
        start=time.perf_counter_ns()
        r=subprocess.run([binaries/f"{program}-{suffix}",*argv],
                         stdin=subprocess.DEVNULL,capture_output=True,check=True,timeout=60)
        duration=time.perf_counter_ns()-start
        assert not r.stderr,r.stderr
        return duration,r.stdout
    for mode in ("sylor","ref"):
        assert run("ray",mode,["--verify"])[1]==b"WORKLOAD=ray_tracer MODE=verify OBLIGATIONS=4/4 VERIFIED=1\n"
        for n in RAY_GOLDEN:
            assert run("ray",mode,["--bench",str(n)])[1]==ray(n)
    cases=[
        ("loop","loop",[],b"14333703\n"),
        ("ray_32","ray",["--bench","32"],ray(32)),
        ("stencil_square","stencil",["256","256","200"],b"ok nx=256 ny=256 steps=200 center_u6=0 checksum=3224156537\n"),
        ("stencil_awkward","stencil",["263","257","257"],b"ok nx=263 ny=257 steps=257 center_u6=0 checksum=444840384\n"),
    ]
    with args.csv.open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(("case","pair","first","sylor_ns","ref_ns","output_sha256"))
        for name,program,argv,want in cases:
            for mode in ("sylor","ref"):
                assert run(program,mode,argv)[1]==want
            order=["sylor","ref"]*15
            rng.shuffle(order)
            rows=[]
            for pair,first in enumerate(order):
                times={}
                for mode in (first,"ref" if first=="sylor" else "sylor"):
                    t,out=run(program,mode,argv)
                    assert out==want,(name,mode,out)
                    times[mode]=t
                rows.append((times["sylor"],times["ref"]))
                w.writerow((name,pair,first,*rows[-1],sha256(want).hexdigest()))
            f.flush()
            med=[round(statistics.median(col)/1e6,3) for col in zip(*rows)]
            print(name,"medians ms",med,"ratio",round(statistics.median(s/r for s,r in rows),3),flush=True)


if __name__=="__main__":
    main()
