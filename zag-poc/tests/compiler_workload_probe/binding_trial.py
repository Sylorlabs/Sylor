"""Exact binary parity and bounded native compiler-on-compiler trial."""
import argparse
import csv
import hashlib
import os
from pathlib import Path
import statistics
import subprocess
import tempfile
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
FIXTURES={
    "tests/compiler_workload_probe/binding_scope.zag": (0,b""),
    "tests/aarch64_parameter_shadow.zag": (42,b""),
    "tests/closure_agg.zag": (0,b"scalar_cap: PASS\nagg_cap: PASS\n"),
    "tests/defer_activation.zag": (0,b""),
}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline",type=Path)
    p.add_argument("candidate",type=Path)
    p.add_argument("--cpu",type=int,required=True)
    p.add_argument("--pairs",type=int,default=5)
    p.add_argument("--csv",type=Path,required=True)
    args=p.parse_args()
    os.sched_setaffinity(0,{args.cpu})
    drivers={"baseline":args.baseline.resolve(),"candidate":args.candidate.resolve()}
    with tempfile.TemporaryDirectory() as tmp,args.csv.open("w",newline="") as f:
        work=Path(tmp)
        paths={v:work/v for v in drivers}
        smoke=work/"smoke.zag"
        smoke.write_text('fn r(a:i64,b:i64)i64{return (a*19+b-17)&255;}\n')
        stress=work/"many_local_reads.zag"
        variables=96
        rounds=24
        body=["fn tally(seed:i64) i64 {"]
        body.extend(f"let v{i}:i64=seed+{i};" for i in range(variables))
        body.append("let sum:i64=0;")
        order=[((j*37)%variables) for j in range(variables)]
        body.extend(f"sum=sum+v{j};" for j in order*rounds)
        body.extend(("return sum;","}",f"fn main() i32 {{if(tally(3)!={rounds*sum(3+j for j in order)}){{return 1;}} return 0;}}"))
        stress.write_text("\n".join(body)+"\n")
        for source,expected in {**FIXTURES,stress:(0,b"")}.items():
            for v,driver in drivers.items():
                subprocess.run([driver,source,paths[v],"owned"],cwd=ROOT,check=True,timeout=120)
                result=subprocess.run([paths[v]],capture_output=True,timeout=15)
                assert (result.returncode,result.stdout)==expected,(source,v,result)
            assert paths["baseline"].read_bytes()==paths["candidate"].read_bytes(),source
        print(f"{len(FIXTURES)+1} native regressions exact, including ELF bytes",flush=True)
        rows=csv.writer(f,lineterminator="\n")
        rows.writerow(("workload","pair","mode","wall_s","user_s","sys_s","max_rss_kib","artifact_sha256","smoke_sha256"))
        timings={v:[] for v in drivers}
        for pair in range(-1,args.pairs):
            results={}
            for v in ("baseline","candidate") if pair%2==0 else ("candidate","baseline"):
                cmd=[drivers[v],"selfhost/native/packed_helper_probe.zag",paths[v],"owned"]
                start=time.perf_counter()
                proc=subprocess.Popen(["timeout","180",*cmd],cwd=ROOT)
                _,status,usage=os.wait4(proc.pid,0)
                proc.returncode=os.waitstatus_to_exitcode(status)
                elapsed=time.perf_counter()-start
                if proc.returncode:
                    raise subprocess.CalledProcessError(proc.returncode,cmd)
                raw=paths[v].read_bytes()
                built=work/(v+".bin")
                subprocess.run([paths[v],smoke,"r",built],cwd=work,check=True,timeout=20)
                payload=built.read_bytes()
                assert payload
                results[v]=(raw,payload)
                if pair>=0:
                    timings[v].append(elapsed)
                    rows.writerow(("compiler",pair,v,elapsed,usage.ru_utime,usage.ru_stime,usage.ru_maxrss,
                                   hashlib.sha256(raw).hexdigest(),hashlib.sha256(payload).hexdigest()))
                    f.flush()
                print(pair,v,round(elapsed,3),usage.ru_maxrss,flush=True)
            assert results["baseline"]==results["candidate"],pair
        print("compiler paired speedup",statistics.median(a/b for a,b in
              zip(timings["baseline"],timings["candidate"])),flush=True)
        timings={v:[] for v in drivers}
        for pair in range(args.pairs):
            exact={}
            for v in ("baseline","candidate") if pair%2==0 else ("candidate","baseline"):
                cmd=[drivers[v],stress,paths[v],"owned"]
                start=time.perf_counter()
                proc=subprocess.Popen(["timeout","120",*cmd],cwd=ROOT)
                _,status,usage=os.wait4(proc.pid,0)
                proc.returncode=os.waitstatus_to_exitcode(status)
                elapsed=time.perf_counter()-start
                if proc.returncode:
                    raise subprocess.CalledProcessError(proc.returncode,cmd)
                exact[v]=paths[v].read_bytes()
                timings[v].append(elapsed)
                rows.writerow(("local-heavy",pair,v,elapsed,usage.ru_utime,usage.ru_stime,usage.ru_maxrss,
                               hashlib.sha256(exact[v]).hexdigest(),""))
                f.flush()
            assert exact["baseline"]==exact["candidate"],pair
        print("local-heavy paired speedup",statistics.median(a/b for a,b in
              zip(timings["baseline"],timings["candidate"])),flush=True)


if __name__=="__main__":
    main()
