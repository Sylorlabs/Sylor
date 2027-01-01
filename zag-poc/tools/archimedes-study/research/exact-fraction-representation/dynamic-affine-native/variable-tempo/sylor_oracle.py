#!/usr/bin/env python3
"""Source-only expected ordinary fixture rows; future actual stdout gate."""
import argparse,hashlib,json
from tempo_model import cases,ticks_for,oracle,whole,approximate
if not __debug__:raise SystemExit("assertions required")
def rows():
    for sc,(m,k) in enumerate(cases()[:3]):
        counts={"scan_segments":0,"fraction_accumulations":0}
        for eid,t in ticks_for(m,k):
            p=oracle(m,t,counts);q,r=divmod(p.numerator,p.denominator);w=whole(q,r)
            f,c=approximate(m,t)
            yield (sc,eid,t,q,w,w//127,w%127,q,w,w if sc!=1 else -1,f,c)
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--actual",type=argparse.FileType("r"));a.add_argument("--expected",type=argparse.FileType("x"))
    arg=a.parse_args();h=hashlib.sha256();n=approx_ceil=0
    for row in rows():
        wire="\n".join(map(str,row))+"\n";h.update(wire.encode())
        if arg.expected:arg.expected.write(wire)
        if arg.actual:
            got=tuple(int(arg.actual.readline()) for _ in row);assert got==row,(n,row,got)
        n+=1;approx_ceil+=row[11]!=row[4]
    if arg.actual:assert not arg.actual.read(1),"extra output"
    print(json.dumps(dict(scope="expected model only" if not arg.actual else "actual full native oracle",
                          rows=n,scalar_fields=12*n,sha256=h.hexdigest(),approx_ceil_wrong=approx_ceil),indent=2))
