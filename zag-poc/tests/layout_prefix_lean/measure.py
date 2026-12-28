#!/usr/bin/env python3
"""Linux paired exact-ELF and executable-smoke experiment for the focused driver."""
import argparse
import csv
import hashlib
import math
import os
from pathlib import Path
import random
import select
import statistics
import subprocess
import tempfile
import time

LEAN = "15a828bac7290c9a628c7549be2d7d78d37a3e2c7c5c04803ee4ac450dc01508"
LARGE = {
    "parser-encoder": ("selfhost/native/packed_helper_probe.zag",
                       "2bf73d226f37f27f6c3bcd0f23f60356285afb106d2f3582e72ae7ad85bb9946"),
    "pixel-backend": ("selfhost/native/packed_pixel_probe.zag",
                      "9ffbff9b67cb6a04e57f8520b3e1ff965908333ae124f22c8e4a03a2538ed68d"),
}
SMALL = {
    "tiny-scalar": "fn main() i32 { return 42; }",
    "tiny-normal": """struct Pair { a:i32,b:i32 }
fn main() i32 { let p:Pair=Pair{.a=15,.b=27}; return p.a+p.b; }""",
}
SPECIAL = {
    "repr-fallback": ("tests/fixtures/driver_layout_x86_arm.zag", 0),
    "aggregate-copy": ("tests/x86_aggregate_param_copy.zag", 42),
}

def sha(data): return hashlib.sha256(data).hexdigest()

def checked(cmd, cwd, code=0):
    proc = subprocess.run(list(map(str,cmd)), cwd=cwd, stdin=subprocess.DEVNULL,
                          capture_output=True, timeout=20)
    if (proc.returncode,proc.stdout,proc.stderr)!=(code,b"",b""):
        raise RuntimeError((cmd,proc.returncode,proc.stdout[:256],proc.stderr[:256]))

def invoke(driver, src, out, cwd, stdout, stderr, hard_limit=120):
    # Measure only driver launch through reap. File creation for diagnostics,
    # ELF validation, checksums and execution of emitted artifacts are outside.
    out.unlink(missing_ok=True)
    argv=list(map(str,[driver,src,out,"owned"]))
    with stdout.open("wb") as so, stderr.open("wb") as se:
        start=time.perf_counter_ns()
        p = subprocess.Popen(argv, cwd=cwd, stdin=subprocess.DEVNULL,
                             stdout=so, stderr=se)
        fd=os.pidfd_open(p.pid)
        q=select.poll()
        q.register(fd, select.POLLIN)
        try:
            healthy=bool(q.poll(math.ceil(hard_limit*1000)))
            if not healthy:
                try: p.kill()
                except ProcessLookupError: pass
            _,status,usage=os.wait4(p.pid,0)
            wall=time.perf_counter_ns()-start
            p.returncode=os.waitstatus_to_exitcode(status)
        finally:
            os.close(fd)
    if not healthy:
        raise TimeoutError(argv)
    if p.returncode or stdout.stat().st_size or stderr.stat().st_size:
        raise RuntimeError((argv,p.returncode,stdout.read_bytes()[:256],stderr.read_bytes()[:256]))
    image=out.read_bytes()
    if not image.startswith(b"\x7fELF"):
        raise RuntimeError(("not ELF",argv))
    return image,(wall,round(usage.ru_utime*1e9),round(usage.ru_stime*1e9),usage.ru_maxrss)

def summarize(rows,rng):
    # Use paired medians; bootstrap resamples within each first-run stratum.
    strata={k:[c/b for tag,b,c in rows if tag==k and b>0] for k in ("base","candidate")}
    ratios=sum(strata.values(),[])
    if not ratios:
        return (None,None,0)
    res=[]
    for _ in range(4000):
        r=sum((rng.choices(v,k=len(v)) for v in strata.values() if v),[])
        res.append(statistics.median(r))
    return statistics.median(ratios),sorted(res)[3799],sum(r<1 for r in ratios)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline",type=Path)
    p.add_argument("candidate",type=Path)
    p.add_argument("--src-root",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cpu",type=int,required=True)
    p.add_argument("--pairs",type=int,default=4)
    p.add_argument("--tiny-pairs",type=int,default=16)
    p.add_argument("--tiny-batch",type=int,default=16)
    p.add_argument("--seed",type=int,default=1729)
    p.add_argument("--check-only",action="store_true")
    p.add_argument("--case",action="append",choices=[*LARGE,*SMALL,*SPECIAL])
    a=p.parse_args()
    for x in (a.pairs,a.tiny_pairs):
        if x<4 or x%2: p.error("pair counts must be even and at least four")
    if a.tiny_batch<1: p.error("tiny batch must be positive")
    os.sched_setaffinity(0,{a.cpu})
    root=a.src_root.resolve()
    out=a.out.resolve()
    if out.is_relative_to(root) or root.is_relative_to(out): p.error("output must stay outside source tree")
    drivers={"base":a.baseline.resolve(),"candidate":a.candidate.resolve()}
    digest={k:sha(f.read_bytes()) for k,f in drivers.items()}
    if digest["base"]!=LEAN: p.error("wrong pinned ea97dbe lean driver")
    if digest["base"]==digest["candidate"]: p.error("identical drivers are not a candidate A/B")
    chosen=a.case or [*LARGE,*SMALL,"repr-fallback","aggregate-copy"]
    if len(chosen)!=len(set(chosen)):p.error("duplicate case")
    out.mkdir(parents=True,exist_ok=False)
    cases={n:(root/s,None,h) for n,(s,h) in LARGE.items()}
    for n,contents in SMALL.items():
        f=out/(n+".zag")
        f.write_text(contents+"\n")
        cases[n]=(f,42,None)
    cases.update({n:(root/s,status,None) for n,(s,status) in SPECIAL.items()})
    smoke=out/"smoke.zag"
    smoke.write_text("fn r(a:i64,b:i64)i64{return (a*19+b-17)&255;}\n")
    dest=out/"binary.elf"
    so,se=out/"compile.stdout",out/"compile.stderr"
    def downstream(name,status):
        if status is not None:
            checked([dest],out,status)
            return sha(f"exit={status};stdout=;stderr=".encode())
        raw=out/"emitted-smoke.bin"
        raw.unlink(missing_ok=True)
        if name=="parser-encoder": checked([dest,smoke,"r",raw],out)
        else: checked([dest,raw,"0"],out)
        data=raw.read_bytes()
        if not data: raise RuntimeError(("empty downstream output",name))
        return sha(data)
    manifest=out/"manifest.txt"
    manifest.write_text(f"cpu={a.cpu}\nseed={a.seed}\nsrc-root={root}\n"+
                        "".join(f"{k}={f} sha256={digest[k]}\n" for k,f in drivers.items()))
    rng=random.Random(a.seed)
    # Preflight doubles as a single warmup per arm. None of it is timed evidence.
    ref={}; refsmd={}
    for name in chosen:
        src,status,pin=cases[name]
        ref[name],_=invoke(drivers["base"], src, dest, root, so, se)
        if pin and sha(ref[name])!=pin: raise ValueError(("unreviewed workload result",name))
        refsmd[name]=downstream(name,status)
        image,_=invoke(drivers["candidate"], src, dest, root, so, se)
        assert image==ref[name],("ELF bytes differ",name)
        assert downstream(name,status)==refsmd[name],("downstream bytes differ",name)
        print("preflight",name,sha(ref[name]),refsmd[name],flush=True)
    if a.check_only:return
    with (out/"process.csv").open("w",newline="") as ff,(out/"blocks.csv").open("w",newline="") as gg:
        pw,bw=(csv.writer(f,lineterminator="\n") for f in (ff,gg))
        pw.writerow(("input","pair","first","mode","process","wall_ns","user_cpu_ns","system_cpu_ns","peak_rss_kib","elf_sha256","downstream_sha256"))
        bw.writerow(("input","pair","first","mode","processes","wall_ns_sum","user_cpu_ns_sum","system_cpu_ns_sum","max_process_rss_kib"))
        # Interleave workload pairs with equal AB/BA first count per workload.
        # Each variation of each pair always runs consecutively and serially.
        jobs=[]
        for name in chosen:
            order=["base","candidate"]*(a.pairs//2 if name in LARGE else a.tiny_pairs//2)
            rng.shuffle(order)
            jobs.extend((name,i,o) for i,o in enumerate(order))
        rng.shuffle(jobs)
        result={n:[] for n in chosen}
        for name,pair,first in jobs:
            src,status,_=cases[name]
            totals={}
            count=1 if name in LARGE else a.tiny_batch
            for mode in (first,"candidate" if first=="base" else "base"):
                samples=[]
                for i in range(count):
                    image,metrics=invoke(drivers[mode],src,dest,root,so,se)
                    assert image==ref[name],("ELF bytes differ during campaign",name,pair,mode,i)
                    samples.append(metrics)
                observed=downstream(name,status)
                assert observed==refsmd[name],("downstream bytes differ during campaign",name,pair,mode)
                # Exact per-process ELF equality proves all batch artifacts are
                # identical to the verified last-run artifact.
                totals[mode]=tuple(sum(s[k] for s in samples) for k in range(3))+(max(s[3] for s in samples),)
                for i,m in enumerate(samples): pw.writerow((name,pair,first,mode,i,*m,sha(ref[name]),observed))
                bw.writerow((name,pair,first,mode,count,*totals[mode]))
            result[name].append((first,totals["base"],totals["candidate"]))
            ff.flush();gg.flush()
            if name in LARGE:
                print(name,pair,first,totals,flush=True)
        for name,rows in result.items():
            print("summary",name,"processes per arm in pair",1 if name in LARGE else a.tiny_batch,flush=True)
            for k,m in enumerate(("wall","user-cpu","system-cpu","peak-rss")):
                ratios=summarize([(tag,b[k],c[k]) for tag,b,c in rows],rng)
                print(m,"median, descriptive upper95, wins",ratios,flush=True)
            print("total-cpu ratio",summarize([(tag,b[1]+b[2],c[1]+c[2]) for tag,b,c in rows],rng),flush=True)

if __name__=="__main__":
    main()
