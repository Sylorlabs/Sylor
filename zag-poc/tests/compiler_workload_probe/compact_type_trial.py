"""Compare independently built baseline and compact-list x86 source drivers."""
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

FIXTURES={f"tests/differential/{n}.zag":(42,b"") for n in
          ("t22_mixed_agg","t32_opt_union","t45_struct_in_union_in_struct","t57_two_ifaces")}
FIXTURES["tests/semantic/generics_monomorphization.zag"] = (42,b"")
FIXTURES["examples/modules_generic.zag"] = (0,b"42\n7\n")


def make_holdout(path):
    # Two distinct kinds, multiple type names, and many irrelevant declarations.
    source = []
    for i in range(18):
        source.append(f"struct Record{i} {{ a:i32,b:i32 }}")
        source.append(f"union Choice{i} {{ record:Record{i}, scalar:i32 }}")
        source.append(f"struct Wrap{i} {{ c:Choice{i}, flag:i32 }}")
        for j in range(12):
            source.append(f"fn decoy_{i}_{j}(x:i32)i32{{return x+{i*j};}}")
        source.append(f"fn calc{i}(w:Wrap{i})i32{{"
                      "switch(w.c){ .record=>|p|{return p.*.a+p.*.b+w.flag;}"
                      " .scalar=>|v|{return v+w.flag;} } return 0; }")
    source.append("fn main() i32 { let total:i64=0;")
    for i in range(18):
        source.append(f"let r{i}:Wrap{i}=Wrap{i}{{.c=Choice{i}{{.record="
                      f"Record{i}{{.a={i},.b={3*i+2}}}}},.flag=4}};")
        source.append(f"let s{i}:Wrap{i}=Wrap{i}{{.c=Choice{i}{{.scalar={7*i+1}}},.flag=5}};")
        source.append(f"total=total+((calc{i}(r{i})+calc{i}(s{i})) as i64);")
    source.append("print_i64(total); return 0; }")
    path.write_text("\n".join(source)+"\n")
    return 0, f"{11*sum(range(18))+12*18}\n".encode()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline",type=Path)
    p.add_argument("compact",type=Path)
    p.add_argument("--cpu",type=int,required=True)
    p.add_argument("--input",choices=[*INPUTS,"type-holdout"],action="append")
    p.add_argument("--pairs",type=int,default=4)
    p.add_argument("--csv",type=Path,required=True)
    p.add_argument("--check-only", action="store_true")
    args=p.parse_args()
    if args.pairs<2:p.error("at least two measured pairs")
    drivers={key:getattr(args,key).resolve() for key in ("baseline","compact")}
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
        print("seven native generic/interface/struct/union fixtures and ELF bytes exact",flush=True)

        if args.check_only: return
        smoke=d/"smoke.zag"
        smoke.write_text("fn r(a:i64,b:i64)i64{return (a*19+b-17)&255;}\n")
        workloads={**INPUTS,"type-holdout":holdout}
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
