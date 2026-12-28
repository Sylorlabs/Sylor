#!/usr/bin/env python3
"""Frozen branch/plan comparison of the staged ray call versus its inline body."""
from hashlib import sha256
import argparse
import csv
import os
from pathlib import Path
import random
import statistics
import subprocess
import time

GOLDEN={1:(3395,150732844647733),4:(13614,257870711793146),
        16:(54989,269135627447925),32:(109993,44920340713474)}
VERIFY=b"WORKLOAD=ray_tracer MODE=verify OBLIGATIONS=4/4 VERIFIED=1\n"
TRACE_SHA="842bfacef6162be88cd15f96871e24e086b9a8e8cd09d632ec9be6b527cdfbb4"

def golden(frames):
    h,c=GOLDEN[frames]
    return f"WORKLOAD=ray_tracer HITS={h} CHECKSUM={c} RAYS={frames*16384} VERIFIED=1\n".encode()

def run(path,*args,status=0):
    r=subprocess.run([path.resolve(),*map(str,args)],capture_output=True,timeout=15)
    assert r.returncode==status and not r.stderr,(path,args,r.returncode,r.stderr,r.stdout[:256])
    return r.stdout

def verify(controls, inline, modes):
    for label,path in modes.items():
        assert run(path,"--verify")==VERIFY,label
        assert not run(path,"--bench",0,status=2),label
        for n in GOLDEN:
            assert run(path,"--bench",n)==golden(n),(label,n)
    assert not run(controls/"slab-controls-sylor")
    variants=(controls/"base-trace-sylor",controls/"stage-trace-sylor",
              inline/"inline-trace-sylor",controls/"stage-trace-cpp")
    nframe=4
    raw=run(variants[0],"--bench",nframe)
    assert sha256(raw).hexdigest()==TRACE_SHA
    bits=raw.splitlines()
    assert len(bits)==1+nframe*16384 and bits[-1]+b"\n"==golden(nframe)
    for path in variants[1:]:
        assert run(path,"--bench",nframe)==raw,path
    print("verified 4 goldens x 4, exact 65536 ray winner/distance/color tuples x 4, zero frames rejected, trace SHA",TRACE_SHA,flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--controls",type=Path,required=True)
    p.add_argument("--inline",type=Path,required=True)
    p.add_argument("--cpu",type=int,required=True)
    p.add_argument("--csv",type=Path)
    args=p.parse_args()
    tool_dir=Path(__file__).resolve().parent
    if args.csv is not None and tool_dir.parent.name == "tests":
        if args.csv.resolve().is_relative_to(tool_dir.parent.parent):
            raise ValueError("generated CSV must stay outside the compiler source tree")
    controls,inline=args.controls,args.inline
    os.sched_setaffinity(0,{args.cpu})
    paths={"base-sylor":controls/"base-sylor","stage-sylor":controls/"stage-sylor",
           "inline-sylor":inline/"inline-sylor","stage-cpp":controls/"stage-cpp"}
    verify(controls,inline,paths)
    if args.csv is None:return
    rng=random.Random(9407)
    with args.csv.open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(("frames","block","position","variant","elapsed_ns","stdout_sha256"))
        for nframe in (1,32):
            blocks=[]
            for _ in range(2):
                base=list(paths)
                rng.shuffle(base)
                rotations=[base[i:]+base[:i] for i in range(4)]
                rng.shuffle(rotations)
                blocks.extend(rotations)
            rows=[]
            for b,order in enumerate(blocks):
                row={}
                for slot,mode in enumerate(order):
                    t0=time.perf_counter_ns()
                    raw=run(paths[mode],"--bench",nframe)
                    ns=time.perf_counter_ns()-t0
                    assert raw==golden(nframe),(mode,nframe)
                    row[mode]=ns
                    w.writerow((nframe,b,slot,mode,ns,sha256(raw).hexdigest()))
                rows.append(row)
                f.flush()
            valid=[d for d in rows if d["stage-sylor"]>d["stage-cpp"]]
            frac=statistics.median((d["stage-sylor"]-d["inline-sylor"])/(d["stage-sylor"]-d["stage-cpp"])
                                   for d in valid) if valid else None
            med={m:round(statistics.median(q[m] for q in rows)*1e-6,4) for m in paths}
            print(nframe,"medians-ms",med,flush=True)
            print(nframe,"call/inline paired speed",round(statistics.median(d["stage-sylor"]/d["inline-sylor"] for d in rows),3),
                  "wins",sum(d["inline-sylor"]<d["stage-sylor"] for d in rows),"/",len(rows),
                  "cpp lead after inline",round(statistics.median(d["inline-sylor"]/d["stage-cpp"] for d in rows),3),flush=True)
            print(nframe,"paired recoverable-gap median",None if frac is None else round(frac,5),
                  "valid blocks",len(valid),"gate",
                  "PASS" if nframe==32 and len(valid)==8 and frac>=0.25 else
                  "NOT-MET" if nframe==32 else "SMALL-DIAGNOSTIC-ONLY",flush=True)

if __name__=="__main__":
    main()
