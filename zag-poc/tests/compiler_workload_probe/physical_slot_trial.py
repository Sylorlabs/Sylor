"""Conservative original-capacity audit of legacy named slots."""
import argparse
import csv
from collections import Counter
from hashlib import sha256
import os
from pathlib import Path
import struct
import subprocess
import tempfile

from frame_shadow import HERE, INPUTS, REGRESSIONS, ROOT, fixture

ROW=struct.Struct("<10q")


def decode(data):
    for tag,kind,owner,disp,cap,req,original,requested,frame,fit in ROW.iter_unpack(data):
        assert tag==9688607 and kind in (1,2) and frame>=0 and fit in (0,1)
        assert requested in (0,1) and original in (-1,0,1)
        if kind==1:
            expected=(0<req<=268435455 and cap>0 and frame>=cap
                      and original==requested and -8*frame<=disp<=-8*cap and req<=cap)
            assert fit==expected,(owner,disp,cap,req,original,requested,frame,fit)
            reason=("fits" if fit else "unknown_alias" if not cap else
                    "storage_kind" if original!=requested else "width_or_bound")
        else:
            assert (cap,req,original,fit)==(0,0,-1,0)
            reason="rebind_no_proof"
        yield kind,owner,disp,cap,req,original,requested,frame,fit,reason


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline",type=Path)
    p.add_argument("shadow",type=Path)
    p.add_argument("--cpu",type=int,required=True)
    p.add_argument("--csv",type=Path,required=True)
    p.add_argument("--only",action="append")
    args=p.parse_args()
    os.sched_setaffinity(0,{args.cpu})
    with tempfile.TemporaryDirectory() as tmp,args.csv.open("w",newline="") as f:
        root=Path(tmp)
        stress=root/"forward_signatures.zag"
        fixture(stress)
        cases={Path(k).stem:(HERE/k,v) for k,v in REGRESSIONS.items()}
        cases.update({"lexical_slot_control":(HERE/"lexical_slot_control.zag",(1,b"")),
                      "t50_catch_reuse":(ROOT/"tests/differential/t50_catch_reuse.zag",(38,b"11225")),
                      "forward_signatures":(stress,(0,b"")),
                      "x86_aggregate_param_copy":(ROOT/"tests/x86_aggregate_param_copy.zag",(42,b""))})
        cases.update({name:(src,None) for name,src in INPUTS.items()})
        w=csv.writer(f,lineterminator="\n")
        w.writerow(("workload","kind","owner","disp","physical_words","requested_words",
                    "original_kind","requested_kind","frame_words","fit","reason"))
        totals=Counter()
        for name in args.only or cases:
            src,expect=cases[name]
            images=[]
            rows=[]
            for i,driver in enumerate((args.baseline.resolve(),args.shadow.resolve())):
                out=root/(str(i)+".elf")
                res=subprocess.run([driver,src,out,"owned"],cwd=ROOT,
                                   capture_output=True,check=True,timeout=120)
                if i==0:
                    assert not res.stderr,(name,res.stderr)
                else:
                    rows=list(decode(res.stderr))
                images.append(out.read_bytes())
                if expect is not None:
                    got=subprocess.run([out],capture_output=True,timeout=10)
                    assert (got.returncode,got.stdout)==expect,(name,got)
            assert images[0]==images[1],name
            stats=Counter(x[-1] for x in rows)
            if name=="lexical_slot_control":
                assert any(r[3]==2 and r[4]==2 and r[8] for r in rows),rows
            totals.update(stats)
            w.writerows((name,*x) for x in rows)
            f.flush()
            print(name,dict(stats),sha256(images[0]).hexdigest(),flush=True)
        if not args.only:
            assert totals["fits"]>0 and totals["rebind_no_proof"]>0,totals


if __name__=="__main__":
    main()
