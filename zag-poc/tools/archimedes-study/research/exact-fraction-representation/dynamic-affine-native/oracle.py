from fractions import Fraction as F
from math import ceil
from random import Random
import subprocess,sys
binary=sys.argv[1]
lo,hi=-(1<<31),(1<<31)-1
values=[lo,lo+1,-48000,-31,-30,-24,-10,-1,0,1,3,7,24,30,31,48000,hi-1,hi]
cases=[(a,b,c) for a in (lo,0,hi) for b in (lo,0,hi) for c in (lo,0,hi)]
cases += [(v,v,v) for v in values] + [(v,-v if v!=lo else hi,0) for v in values]
r=Random(768)
cases += [(r.randint(lo,hi),r.randint(lo,hi),r.randint(lo,hi)) for _ in range(160)]
for a,b,c in cases:
    e=[ceil(F(a,24)+F(b,30)+F(c,48000)),
       ceil(2*(F(a,7)+F(b,5)-F(c,3))+F(1,10)),
       ceil(F(a-b,48)-F(b,30)+F(c,3)-F(c,3)-F(1,4)),
       (abs(a)//3)*(-1 if a<0 else 1)]
    p=subprocess.run([binary,str(a),str(b),str(c)],capture_output=True,timeout=3)
    actual=p.stdout.decode().splitlines()
    assert p.returncode==0 and not p.stderr and actual==list(map(str,e)),(a,b,c,e,actual,p.stderr)
print(f'{len(cases)} dynamic executions, {len(cases)*4} independent exact/legacy outputs PASS')
