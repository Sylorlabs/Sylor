"""Compare scan signature sharing on focused native compiler workloads."""
import argparse
import csv
from hashlib import sha256
import os
from pathlib import Path
import random
import subprocess
import tempfile
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
INPUTS={
    "parser-encoder":"selfhost/native/packed_helper_probe.zag",
    "pixel-backend":"selfhost/native/packed_pixel_probe.zag",
}
REGRESSIONS={
    "binding_scope.zag": (0,b""),
    "../aarch64_parameter_shadow.zag": (42,b""),
    "../closure_agg.zag": (0,b"scalar_cap: PASS\nagg_cap: PASS\n"),
    "../defer_activation.zag": (0,b""),
    "../native_nested_sret.zag": (42,b""),
}

def fixture(path):
    # All wrappers call a function declared later and use an inferred
    # aggregate result. Their unreachable siblings still need frame scans.
    lines=["struct Pair { a: i64, b: i64 }"]
    for i in range(192):
        lines.append(f"fn wrap_{i}(x:i64) i64 {{ let p = mk(x+{i}); return p.a+p.b; }}")
    lines.append("fn mk(x:i64) Pair { return Pair{.a=x,.b=x+5}; }")
    lines.append("fn main() i32 { if (wrap_0(3)!=11 || wrap_191(3)!=393) {return 1;} return 0;}")
    path.write_text("\n".join(lines)+"\n")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline",type=Path)
    p.add_argument("candidate",type=Path)
    p.add_argument("--cpu",type=int,required=True)
    p.add_argument("--pairs",type=int,default=5)
    p.add_argument("--csv",type=Path,required=True)
    p.add_argument("--input",choices=list(INPUTS),action="append")
    args=p.parse_args()
    if args.pairs<3:
        p.error("need at least three measured pairs")
    os.sched_setaffinity(0,{args.cpu})
    rng=random.Random(65713)
    variants={x:getattr(args,x).resolve() for x in ("baseline","candidate")}
    with tempfile.TemporaryDirectory() as tmp,args.csv.open("w",newline="") as csvfile:
        root=Path(tmp)
        writer=csv.writer(csvfile,lineterminator="\n")
        writer.writerow(("workload","pair","variant","phase","ns","peak_rss_kib","artifact_sha256"))
        smoke=root/"smoke.zag"
        smoke.write_text("fn r(a:i64,b:i64)i64{return (a*19+b-17)&255;}\n")
        generated=root/"many-signatures.zag"
        fixture(generated)
        for src,expected in {**{str(HERE/k):v for k,v in REGRESSIONS.items()},
                             str(generated):(0,b"")}.items():
            payloads=[]
            for variant,driver in variants.items():
                dest=root/(variant+".elf")
                subprocess.run([driver,src,dest,"owned"],cwd=ROOT,check=True,timeout=90)
                result=subprocess.run([dest],capture_output=True,timeout=10)
                assert (result.returncode,result.stdout)==expected,(src,variant,result)
                payloads.append(dest.read_bytes())
            assert payloads[0]==payloads[1],src
        print("Six executable regressions and ELF outputs exact",flush=True)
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
                    if log.stat().st_size:
                        raise ValueError(log.read_bytes())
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
                    assert exact["baseline"]==exact["candidate"]


if __name__=="__main__":
    main()
