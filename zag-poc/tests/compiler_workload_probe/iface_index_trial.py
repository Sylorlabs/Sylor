"""Compare independently built baseline and frozen-index x86 source drivers."""
import argparse
import csv
from hashlib import sha256
import os
from pathlib import Path
import random
import subprocess
import tempfile
import time
from phase_trace import INPUTS, ROOT

FIXTURES={"examples/interfaces.zag":(0,b"75\n36\n"),
          **{f"tests/differential/{n}.zag":(42,b"") for n in
             ("t12_iface_mixed","t35_iface_mutate","t57_two_ifaces")},
          "tests/x86_aggregate_param_copy.zag":(42,b"")}


def make_holdout(path):
    # Distinct counts stress the index. All methods and all wrapper groups run.
    source = ["struct Value { v:i32 }"]
    terms = []
    for i in range(12):
        arity = i % 4 + 1
        names = [f"method_{i}_{j}" for j in range(arity)]
        source.append(f"interface Face{i} {{ " +
                      " ".join(f"fn {name}(self,x:i32)i32;" for name in names) + " }")
        for j, name in enumerate(names):
            source.append(f"fn (self:Value) {name}(x:i32)i32"
                          f"{{return self.v+({j+1}*x)+{i*3+j};}}")
        for w in range(10):
            sums = "+".join(f"o.{name}(x)" for name in names)
            source.append(f"fn wrap_{i}_{w}(o:Face{i},x:i32)i32{{return {sums};}}")
            source.append(f"fn decoy_{i}_{w}(x:i32)i32{{return x+{i*w};}}")
            terms.append((i, arity, w))
    source.append("fn main() i32 { let v:Value=Value{.v=11}; let total:i64=0;")
    for i, _, w in terms:
        source.append(f"total=total+(wrap_{i}_{w}(v,{i+w}) as i64);")
    source.append("print_i64(total); return 0; }")
    path.write_text("\n".join(source)+"\n")
    expected = sum(n*(11+3*i)+n*(n-1)//2+(i+w)*n*(n+1)//2 for i,n,w in terms)
    return (0, f"{expected}\n".encode())


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline",type=Path)
    p.add_argument("index",type=Path)
    p.add_argument("--cpu",type=int,required=True)
    p.add_argument("--input",choices=[*INPUTS,"interface-holdout"],action="append")
    p.add_argument("--pairs",type=int,default=4)
    p.add_argument("--csv",type=Path,required=True)
    args=p.parse_args()
    if args.pairs<2:p.error("at least two measured pairs")
    drivers={key:getattr(args,key).resolve() for key in ("baseline","index")}
    os.sched_setaffinity(0,{args.cpu})
    rng=random.Random(149529)
    with tempfile.TemporaryDirectory() as tmp,args.csv.open("w",newline="") as f:
        d=Path(tmp)
        w=csv.writer(f,lineterminator="\n")
        w.writerow(("workload","pair","mode","wall_ns","cpu_ns","rss_kib","sha256"))
        dest=d/"output"
        def run(src,mode):
            argv=[drivers[mode],src,dest,"owned"]
            errors=d/"stderr"
            start=time.perf_counter_ns()
            with errors.open("wb") as err:
                q=subprocess.Popen(["timeout","140",*argv],cwd=ROOT,stderr=err)
                _,s,r=os.wait4(q.pid,0)
                q.returncode=os.waitstatus_to_exitcode(s)
            wall=time.perf_counter_ns()-start
            if q.returncode:
                raise subprocess.CalledProcessError(q.returncode,argv,stderr=errors.read_bytes())
            return dest.read_bytes(),errors.read_bytes(),(wall,round((r.ru_utime+r.ru_stime)*1e9),r.ru_maxrss)

        holdout=d/"holdout.zag"
        fixtures={**FIXTURES,holdout:make_holdout(holdout)}
        for src,expect in fixtures.items():
            variants=[]
            for mode in drivers:
                elf,err,_=run(src,mode)
                assert not err,err
                r=subprocess.run([dest],capture_output=True,timeout=10)
                assert (r.returncode,r.stdout)==expect,(src,mode,r)
                variants.append(elf)
            assert variants[0]==variants[1],src
        print("six native interface / aggregate fixtures and ELF bytes exact",flush=True)

        smoke=d/"smoke.zag"
        smoke.write_text("fn r(a:i64,b:i64)i64{return (a*19+b-17)&255;}\n")
        workloads={**INPUTS,"interface-holdout":holdout}
        for name in args.input or workloads:
            src=workloads[name]
            expected,err,_=run(src,"baseline")
            assert not err,err
            target=None
            for pair in range(-1,args.pairs):
                order=list(drivers)
                rng.shuffle(order)
                for mode in order:
                    elf,err,measure=run(src,mode)
                    assert not err and elf==expected,(name,mode)
                    if name=="parser-encoder":
                        packed=d/"compiled.bin"
                        subprocess.run([dest,smoke,"r",packed],cwd=d,check=True,timeout=15)
                        obj=packed.read_bytes()
                        if target is None: target=obj
                        assert obj and obj==target,(name,mode)
                    if pair>=0:
                        w.writerow((name,pair,mode,*measure,sha256(elf).hexdigest()))
                        f.flush()
                    print(name,pair,mode,*measure,flush=True)


if __name__=="__main__":
    main()
