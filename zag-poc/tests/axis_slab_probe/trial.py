#!/usr/bin/env python3
"""Correctness-first 2x2 A/B on matching fixed-point ray renderers."""
import argparse
import csv
import hashlib
import os
from pathlib import Path
import random
import statistics
import subprocess
import time

MODES=("base-sylor","stage-sylor","base-cpp","stage-cpp")
GOLDEN={1:(3395,150732844647733),4:(13614,257870711793146),
        16:(54989,269135627447925),32:(109993,44920340713474)}
VERIFY=b"WORKLOAD=ray_tracer MODE=verify OBLIGATIONS=4/4 VERIFIED=1\n"

def golden(frames):
    h,c=GOLDEN[frames]
    return f"WORKLOAD=ray_tracer HITS={h} CHECKSUM={c} RAYS={frames*16384} VERIFIED=1\n".encode()

def checked_run(bindir,name,*args,expected=0):
    r=subprocess.run([bindir/name,*map(str,args)],capture_output=True,timeout=15)
    assert r.returncode==expected and not r.stderr,(name,args,r.returncode,r.stderr,r.stdout[:256])
    return r.stdout

def verify(bindir):
    assert not checked_run(bindir,"slab-controls-sylor")
    for n in MODES:
        assert checked_run(bindir,n,"--verify")==VERIFY
        assert not checked_run(bindir,n,"--bench","0",expected=2)
        for frames in GOLDEN:
            assert checked_run(bindir,n,"--bench",frames)==golden(frames),(n,frames)
    traces=("base-trace-sylor","stage-trace-sylor","base-trace-cpp","stage-trace-cpp")
    frames=4
    expected=checked_run(bindir,traces[0],"--bench",frames)
    lines=expected.splitlines()
    assert len(lines)==frames*16384+1 and lines[-1]+b"\n"==golden(frames)
    for line in lines[:-1]:
        v=int(line)
        assert 0<=v and 1<=v>>28<=65536000 and ((v>>24)&15)<=8
    for n in traces[1:]:
        assert checked_run(bindir,n,"--bench",frames)==expected,n
    print("native interval controls, zero-frame rejection, 4 goldens x 4 variants, 65536 per-ray tuples x 4 exact",
          hashlib.sha256(expected).hexdigest(),flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bindir",type=Path,required=True)
    p.add_argument("--cpu",type=int,required=True)
    p.add_argument("--csv",type=Path)
    p.add_argument("--blocks",type=int,choices=(4,8,12),default=8)
    a=p.parse_args()
    os.sched_setaffinity(0,{a.cpu})
    bindir=a.bindir.resolve()
    verify(bindir)
    if a.csv is None:
        return
    rng=random.Random(4524)
    with a.csv.open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(("frames","block","order","mode","end_to_end_ns","stdout_sha256"))
        for nframe in (1,32):
            data=[]
            orders=[]
            for _ in range(a.blocks//4):
                base=list(MODES)
                rng.shuffle(base)
                ords=[base[i:]+base[:i] for i in range(4)]
                rng.shuffle(ords)
                orders+=ords
            for b,order in enumerate(orders):
                row={}
                for position,mode in enumerate(order):
                    start=time.perf_counter_ns()
                    out=checked_run(bindir,mode,"--bench",nframe)
                    t=time.perf_counter_ns()-start
                    assert out==golden(nframe)
                    row[mode]=t
                    w.writerow((nframe,b,position,mode,t,hashlib.sha256(out).hexdigest()))
                data.append(row)
            f.flush()
            print(nframe,"medians-ms",{k:round(statistics.median(d[k] for d in data)/1e6,4) for k in MODES})
            for lang in ("sylor","cpp"):
                base,stage=(f"base-{lang}",f"stage-{lang}")
                ratio=statistics.median(d[base]/d[stage] for d in data)
                print(nframe,lang,"paired stage speed", round(ratio,3),
                      "wins",sum(d[stage]<d[base] for d in data),"/",len(data))
            print(nframe,"matched staged C++ lead",
                  round(statistics.median(d["stage-sylor"]/d["stage-cpp"] for d in data),3),flush=True)

if __name__=="__main__":
    main()
