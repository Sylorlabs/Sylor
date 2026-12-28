"""Compare legacy, allocation-free suffix, and frozen interface-count index."""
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
from phase_trace import INPUTS, ROOT

MODES={"baseline":"","suffix":"iface-suffix","index":"iface-index"}
FIXTURES={"examples/interfaces.zag":(0,b"75\n36\n"),
          **{f"tests/differential/{n}.zag":(42,b"") for n in
             ("t12_iface_mixed","t35_iface_mutate","t57_two_ifaces")},
          "tests/x86_aggregate_param_copy.zag":(42,b"")}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("driver",type=Path)
    p.add_argument("--cpu",type=int,required=True)
    p.add_argument("--input",choices=list(INPUTS),action="append")
    p.add_argument("--pairs",type=int,default=4)
    p.add_argument("--csv",type=Path,required=True)
    args=p.parse_args()
    if args.pairs<2:p.error("at least two measured pairs")
    driver=args.driver.resolve()
    os.sched_setaffinity(0,{args.cpu})
    rng=random.Random(149529)
    with tempfile.TemporaryDirectory() as tmp,args.csv.open("w",newline="") as f:
        d=Path(tmp)
        w=csv.writer(f,lineterminator="\n")
        w.writerow(("workload","pair","mode","wall_ns","cpu_ns","rss_kib","sha256"))
        dest=d/"output"
        def run(src,mode):
            argv=[driver,src,dest,"owned",mode]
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

        for src,expect in FIXTURES.items():
            variants=[]
            for mode in MODES.values():
                elf,err,_=run(src,mode)
                assert not err,err
                r=subprocess.run([dest],capture_output=True,timeout=10)
                assert (r.returncode,r.stdout)==expect,(src,mode,r)
                variants.append(elf)
            assert variants[0]==variants[1]==variants[2],src
        print("five native interface / aggregate fixtures and ELF bytes exact",flush=True)

        smoke=d/"smoke.zag"
        smoke.write_text("fn r(a:i64,b:i64)i64{return (a*19+b-17)&255;}\n")
        for name in args.input or INPUTS:
            src=INPUTS[name]
            expected,raw,_=run(src,"iface-audit")
            counts=struct.unpack("<6q",raw)
            calls,hits,visits,sc,sh,sv=counts
            assert 0<=hits<=calls<=visits and 0<=sh<=sc<=calls and sv<=visits
            print(name,"calls,hits,visits,scan_calls,scan_hits,scan_visits",counts,flush=True)
            target=None
            for pair in range(-1,args.pairs):
                order=list(MODES)
                rng.shuffle(order)
                for mode in order:
                    elf,err,measure=run(src,MODES[mode])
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
