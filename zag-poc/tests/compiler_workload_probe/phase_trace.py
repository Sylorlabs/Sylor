"""Measure the existing source-to-ELF route; strict raw tag and artifact parity."""
import argparse
import csv
from hashlib import sha256
import os
from pathlib import Path
import random
import struct
import subprocess
import tempfile
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
INPUTS={
    "parser-encoder":"selfhost/native/packed_helper_probe.zag",
    "pixel-backend":"selfhost/native/packed_pixel_probe.zag",
}
ORDER=(0,1,2,100,101,102,103,104,105,106,3,4,5,6,7,8)
LABELS=("file-read","parse/imports","lower-wrapper","numeric-runtime-scan","generic-inference",
        "generic-expansion","symbol-collection","body-preparation","body-lowering",
        "runtime-tail/cleanup","regalloc","freedom","peephole","encode","elf-write")
RECORD=struct.Struct("<3q")


def parse(raw):
    if len(raw)!=len(ORDER)*RECORD.size:
        raise ValueError(f"unexpected trace bytes: {len(raw)}")
    triples=list(RECORD.iter_unpack(raw))
    if tuple(t[0] for t in triples)!=ORDER:
        raise ValueError("bad trace boundary order")
    if any(not 0<=nano<10**9 or sec<=0 for _,sec,nano in triples):
        raise ValueError("invalid clock fields")
    timestamps=[sec*10**9+nano for _,sec,nano in triples]
    durations=[b-a for a,b in zip(timestamps,timestamps[1:])]
    if any(t<0 for t in durations):
        raise ValueError("clock moved backwards")
    return durations


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline",type=Path)
    p.add_argument("profile",type=Path)
    p.add_argument("--cpu",type=int,required=True)
    p.add_argument("--pairs",type=int,default=5)
    p.add_argument("--csv",type=Path,required=True)
    p.add_argument("--input",choices=list(INPUTS),action="append")
    args=p.parse_args()
    if args.pairs<3:
        p.error("need at least three measured pairs")
    os.sched_setaffinity(0,{args.cpu})
    rng=random.Random(65713)
    variants={x:getattr(args,x).resolve() for x in ("baseline","profile")}
    with tempfile.TemporaryDirectory() as tmp,args.csv.open("w",newline="") as csvfile:
        root=Path(tmp)
        writer=csv.writer(csvfile,lineterminator="\n")
        writer.writerow(("workload","pair","variant","phase","ns","peak_rss_kib","artifact_sha256"))
        smoke=root/"smoke.zag"
        smoke.write_text("fn r(a:i64,b:i64)i64{return (a*19+b-17)&255;}\n")
        for name in args.input or INPUTS:
            reference_hash=None
            for pair in range(-1,args.pairs):
                order=list(variants)
                rng.shuffle(order)
                exact={}
                for variant in order:
                    dest=root/(variant+".elf")
                    log=root/(variant+".phase")
                    command=["timeout","120",variants[variant],INPUTS[name],dest,"owned"]
                    start=time.perf_counter_ns()
                    with log.open("wb") as output:
                        proc=subprocess.Popen(command,cwd=ROOT,stderr=output,
                                              stdout=subprocess.DEVNULL)
                        _,status,usage=os.wait4(proc.pid,0)
                        proc.returncode=os.waitstatus_to_exitcode(status)
                    wall=time.perf_counter_ns()-start
                    if proc.returncode:
                        raise subprocess.CalledProcessError(proc.returncode,command)
                    raw=dest.read_bytes()
                    digest=sha256(raw).hexdigest()
                    if reference_hash is None:
                        reference_hash=digest
                    assert digest==reference_hash,(name,pair,variant)
                    trace={}
                    if variant=="profile":
                        trace=dict(zip(LABELS,parse(log.read_bytes()),strict=True))
                        trace["unattributed-process"]=wall-sum(trace.values())
                        assert trace["unattributed-process"]>=0
                    elif log.stat().st_size:
                        raise ValueError("unexpected baseline diagnostic")
                    if name=="parser-encoder":
                        packed=root/(variant+".bin")
                        subprocess.run([dest,smoke,"r",packed],check=True,timeout=15,cwd=root)
                        exact[variant]=packed.read_bytes()
                        assert exact[variant]
                    if pair>=0:
                        trace.update(wall=wall,user_cpu=round(usage.ru_utime*1e9),
                                     system_cpu=round(usage.ru_stime*1e9))
                        for phase,ns in trace.items():
                            writer.writerow((name,pair,variant,phase,ns,usage.ru_maxrss,digest))
                        csvfile.flush()
                    print(name,pair,variant,round(wall/1e9,3),usage.ru_maxrss,flush=True)
                if exact:
                    assert exact["baseline"]==exact["profile"]


if __name__=="__main__":
    main()
