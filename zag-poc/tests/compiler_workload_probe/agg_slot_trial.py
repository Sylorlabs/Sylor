"""Join raw aggregate-call reservations to emitted widths; no code changes."""
import argparse
import csv
import os
from pathlib import Path
from collections import Counter
from hashlib import sha256
import struct
import subprocess
import tempfile

from frame_shadow import INPUTS, ROOT, HERE, REGRESSIONS, fixture

ROW = struct.Struct("<8q")
FIELDS = ("kind","callee","arg_index","capacity","formal","actual","instruction_check")


def inspect(raw):
    rows=[]
    for magic, kind, label, index, cap, need, actual, ok in ROW.iter_unpack(raw):
        if magic!=7714931 or kind not in (1,2,3,4,5) or ok not in (0,1):
            raise ValueError((magic,kind,label,index,cap,need,actual,ok))
        rows.append((kind,label,index,cap,need,actual,ok))
    return rows


def joins(rows):
    entries={}
    for kind,label,index,cap,need,actual,ok in rows:
        if kind==3:
            if label in entries or label<0 or not ok or need<=0:
                raise ValueError(("bad entry",label,need,ok))
            entries[label]=need
    joined=Counter()
    for kind,label,index,cap,need,actual,ok in rows:
        if not ok:
            joined["bad_instruction"]+=1
        if kind==2:
            if label not in entries:
                joined["no_callee_layout"]+=1
            elif cap<entries[label]:
                joined["short_sret"]+=1
            else:
                joined["matched_sret"]+=1
        if kind==4:
            if label not in entries:
                joined["unmatched_copy_return"]+=1
            elif actual!=entries[label]:
                joined["bad_copy_return"]+=1
            else:
                joined["matched_copy_return"]+=1
    return joined


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base",type=Path)
    parser.add_argument("candidate",type=Path)
    parser.add_argument("--cpu",required=True,type=int)
    parser.add_argument("--csv",required=True,type=Path)
    args=parser.parse_args()
    os.sched_setaffinity(0,{args.cpu})
    # Counterexamples to the independent per-label sret join.
    good=[(2,101,0,16,0,0,1),(3,101,0,0,16,0,1),(4,101,0,0,16,16,1)]
    assert joins(good)=={"matched_sret":1,"matched_copy_return":1}
    assert joins([(2,101,0,8,0,0,1),*good[1:]])["short_sret"]==1
    assert joins([(2,102,0,16,0,0,1),*good[1:]])["no_callee_layout"]==1
    assert joins([*good[:2],(4,101,0,0,16,8,1)])["bad_copy_return"]==1
    with tempfile.TemporaryDirectory() as tmp,args.csv.open("w",newline="") as f:
        d=Path(tmp)
        stress=d/"forward_signatures.zag"
        fixture(stress)
        cases={Path(src).stem:(HERE/src,e) for src,e in REGRESSIONS.items()}
        cases.update({"forward_signatures":(stress,(0,b"")),
                      "x86_aggregate_param_copy":(ROOT/"tests/x86_aggregate_param_copy.zag",(42,b""))})
        cases.update({name:(src,None) for name,src in INPUTS.items()})
        w=csv.writer(f,lineterminator="\n")
        w.writerow(("workload",*FIELDS))
        counts=Counter()
        for name,(src,expected) in cases.items():
            payloads=[]
            rows=[]
            for driver in (args.base.resolve(),args.candidate.resolve()):
                dest=d/(driver.name+".elf")
                result=subprocess.run([driver,src,dest,"owned"],cwd=ROOT,
                                      capture_output=True,timeout=120,check=True)
                if driver==args.base.resolve():
                    assert not result.stderr
                else:
                    rows=inspect(result.stderr)
                payloads.append(dest.read_bytes())
                if expected is not None:
                    r=subprocess.run([dest],capture_output=True,timeout=5)
                    assert (r.returncode,r.stdout)==expected,(src,r)
            assert payloads[0]==payloads[1],name
            counts.update(row[0] for row in rows)
            summary=joins(rows)
            w.writerows((name,*row) for row in rows)
            f.flush()
            print(name,dict(sorted(Counter(r[0] for r in rows).items())),dict(summary),
                  sha256(payloads[0]).hexdigest(),flush=True)
            assert not any(summary[k] for k in ("short_sret","bad_copy_return","bad_instruction")), name
        assert all(counts[i]>0 for i in (1,2,3,4)),counts


if __name__=="__main__":
    main()
