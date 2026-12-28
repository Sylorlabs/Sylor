"""Semantic A/B for declaration publication; native ELF need not match."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import tempfile

from frame_shadow import INPUTS, ROOT, HERE, REGRESSIONS, fixture


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("base", type=Path)
    p.add_argument("candidate", type=Path)
    p.add_argument("--cpu", type=int, required=True)
    args=p.parse_args()
    os.sched_setaffinity(0,{args.cpu})
    with tempfile.TemporaryDirectory() as work:
        d=Path(work)
        cases={Path(x).stem:(HERE/x,v,v) for x,v in REGRESSIONS.items()}
        gen=d/"forward_signatures.zag"
        fixture(gen)
        cases["forward_signatures"]=(gen,(0,b""),(0,b""))
        cases["x86_aggregate_param_copy"]=(ROOT/"tests/x86_aggregate_param_copy.zag",(42,b""),(42,b""))
        cases["lexical_slot_control"]=(HERE/"lexical_slot_control.zag",(1,b""),(0,b""))
        smoke=d/"smoke.zag"
        smoke.write_text("fn r(a:i64,b:i64)i64{return (a*19+b-17)&255;}\n")
        cases.update({name:(src,None,None) for name,src in INPUTS.items()})
        for name,(src,*expected) in cases.items():
            native=[]
            downstream=[]
            for mode,compiler,expect in zip(("base","fresh"),
                          (args.base.resolve(),args.candidate.resolve()),expected):
                dest=d/(mode+".elf")
                subprocess.run([compiler,src,dest,"owned"],cwd=ROOT,check=True,timeout=120)
                native.append(sha256(dest.read_bytes()).hexdigest())
                if expect is not None:
                    r=subprocess.run([dest],capture_output=True,timeout=5)
                    assert (r.returncode,r.stdout)==expect,(name,mode,r,expect)
                    print(name,mode,"exit",r.returncode,native[-1],flush=True)
                else:
                    packed=d/(mode+".bin")
                    cmd=[dest,smoke,"r",packed] if name=="parser-encoder" else [dest,packed,"0"]
                    subprocess.run(cmd,cwd=d,check=True,timeout=20)
                    downstream.append(packed.read_bytes())
                    assert downstream[-1],(name,mode)
                    print(name,mode,len(downstream[-1]),sha256(downstream[-1]).hexdigest(),
                          native[-1],flush=True)
            if downstream:
                assert downstream[0]==downstream[1],name
            print("ELF-identical",name,native[0]==native[1],flush=True)


if __name__=="__main__":
    main()
