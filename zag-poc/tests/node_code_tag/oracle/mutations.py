#!/usr/bin/env python3
"""Prove the independent checks reject plausible bad provided traces."""
import argparse
from pathlib import Path
import verify

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("trace",type=Path)
p.add_argument("fixtures",type=Path)
a=p.parse_args()
fixtures=a.fixtures.resolve()
target=fixtures/"qualified-root.syl"
original=a.trace.read_bytes()
verify.parse_trace(original,target,[fixtures],(5,2,2,0,37))
base=original.decode().splitlines()
events={int(r[1]):(r[2],int(r[3])) for l in base if (r:=l.split("|"))[0]=="E"}
def fail(label,index,col,change,want):
    rows=list(base)
    r=rows[index].split("|")
    r[col]=str(change(r[col]))
    rows[index]="|".join(r)
    bad=("\n".join(rows)+"\n").encode()
    try: verify.parse_trace(bad,target,[fixtures],(5,2,2,0,37))
    except ValueError as e:
        assert want in str(e),(label,want,e)
        print(label,"rejected:",want)
    else: raise SystemExit(f"mutant survived: {label}")
fld=next(i for i,r in enumerate(base) if r.startswith("O|19|<root>|"))
fe=next(i for i,r in enumerate(base) if r=="E|19|D|17")
clone=next(i for i,s in enumerate(base) if (r:=s.split("|"))[0]=="O" and events[int(r[1])][0]=="C")
fail("stable_id_bit",fld,7,lambda h:int(h)^1,"stable ID")
fail("wrong_original_kind",fe,3,lambda _:21,"stable ID")
fail("line_column_off_1",fld,4,lambda h:int(h)+1,"exact span coordinate")
fail("counterfeit_clone_id",clone,7,lambda h:int(h)^1,"clone has no prior direct")
